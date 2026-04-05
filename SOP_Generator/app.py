import streamlit as st
try:
    import google.genai as genai
except Exception:
    try:
        from google.generativeai.files import upload_file, get_file
        import google.generativeai as genai
    except Exception:
        # fall back to a minimal placeholder
        genai = None
        upload_file = None
        get_file = None
import time 
from pathlib import Path
from pydantic import BaseModel

from Agents.agent_wrapper import AgentConfig, AgentWrapper
from Agents.pdf_agent import extract_pdf_text
from Agents.toc_agent import generate_toc_from_text
from Agents.content_agent import ContentAgent, ContentAgentConfig
from Agents.pdf_writer import generate_pdf_from_toc_and_pdf
from dotenv import load_dotenv
load_dotenv()

import os

API_KEY = os.getenv("GOOGLE_API_KEY")

# Allow user to prefer which Google client to use. This sets an env var used by
# agent modules that import google.genai / google.generativeai lazily.
use_pref = None
try:
    use_pref = os.getenv("GOOGLE_CLIENT_PREFERENCE", None)
except Exception:
    use_pref = None

choice = st.sidebar.selectbox("Preferred Google client", ["auto", "genai", "generativeai"], index=0)
if choice and choice != "auto":
    os.environ["GOOGLE_CLIENT_PREFERENCE"] = choice
    st.sidebar.info("Preference set — reload the app to apply the selection to lazy imports.")

# Page Configuration
st.set_page_config(
    page_title="SOP Generator", 
    page_icon=":memo:", layout="wide"
    )

st.title("SOP Generator :memo:")
st.header("Create Standard Operating Procedures with AI")

@st.cache_resource
def initialize_agent():
    """Try to lazily initialize a `phi` Agent. If `phi` is not installed
    or the Agent constructor doesn't match expected parameters, return None.
    """
    # return a configured AgentWrapper
    cfg = AgentConfig()
    return AgentWrapper(cfg)

    # The app will extract PDF text locally and pass the content to the agent prompt

    # Create a model instance if the constructor allows a simple id
    model = None
    try:
        model = Gemini(id="gemini-2.5-flash")
    except Exception:
        # fallback: try no-arg constructor
        try:
            model = Gemini()
        except Exception:
            model = None

    # Attempt to instantiate Agent with common argument patterns; fail safely
    try:
        try:
            agent = Agent(model=model, markdown=True, show_tool_calls=True)
        except TypeError:
            # Try a different constructor signature if available
            agent = Agent(provider="google", agent_id="sop-generator", model=model)
    except Exception as e:
        st.warning(f"Failed to initialize Agent: {e}")
        return None

    return agent


def call_agent(agent, pdf_path: str):
    """Call our AgentWrapper to generate an SOP from a PDF path."""
    if agent is None:
        return None
    try:
        return agent.generate_sop(pdf_path)
    except Exception as e:
        return None


st.write("Upload a PDF file containing the content for which you want to generate an SOP. The agent will analyze the content and create a structured SOP based on the information provided.")
## Initialize the agent
multimodal_agent = initialize_agent()
pdf_file = st.file_uploader("Upload a PDF file", type=["pdf"],help="Upload a PDF file containing the content for which you want to generate an SOP.")
if pdf_file is not None:
    with st.spinner("Processing the PDF file..."):
        # Save the uploaded PDF file to a persistent temp_files directory
        temp_dir = Path("temp_files")
        temp_dir.mkdir(parents=True, exist_ok=True)
        # Use the uploaded filename if available, otherwise a timestamped name
        filename = getattr(pdf_file, "name", None) or f"uploaded_{int(time.time())}.pdf"
        temp_pdf_path = temp_dir / filename
        with open(temp_pdf_path, "wb") as f:
            f.write(pdf_file.getbuffer())
        
        # Extract text from the uploaded PDF locally (prefer PyPDF2 or PyMuPDF)
        def extract_pdf_text(path: str) -> str:
            try:
                from PyPDF2 import PdfReader
                reader = PdfReader(path)
                texts = []
                for p in reader.pages:
                    try:
                        texts.append(p.extract_text() or "")
                    except Exception:
                        continue
                return "\n\n".join(texts)
            except Exception:
                try:
                    import fitz  # PyMuPDF
                    doc = fitz.open(path)
                    text = []
                    for page in doc:
                        text.append(page.get_text())
                    return "\n\n".join(text)
                except Exception:
                    return "(unable to extract PDF content on this system)"

        pdf_text = extract_pdf_text(str(temp_pdf_path))

        # Create a prompt for the agent to analyze the PDF content and generate an SOP
        prompt = f"Analyze the content of the uploaded PDF and generate a structured Standard Operating Procedure (SOP) based on the information provided.\n\nPDF Text:\n{pdf_text}"
        
        # Generate TOC (already done in AgentWrapper when producing SOP),
        # but we also support generating detailed content via ContentAgent.
        content_agent = ContentAgent(ContentAgentConfig())
        try:
            detailed = content_agent.generate_from_toc(generate_toc_from_text(pdf_text), str(temp_pdf_path))
        except Exception as e:
            detailed = None

        # If we have a detailed generation, display it; otherwise attempt multimodal agent
        if detailed:
            st.subheader("Generated SOP:")
            # Show text preview
            st.markdown(detailed)
            # Generate a PDF from the TOC and detailed content
            try:
                # Use the heuristic TOC generator to get items and then create PDF
                toc_text = generate_toc_from_text(pdf_text)
                out_pdf = temp_dir / f"generated_sop_{int(time.time())}.pdf"
                out_path = generate_pdf_from_toc_and_pdf(toc_text, str(temp_pdf_path), str(out_pdf))
                if out_path:
                    with open(out_path, "rb") as fh:
                        st.download_button("Download SOP PDF", fh, file_name=Path(out_path).name)
                    st.success(f"Generated PDF saved to {out_path}")
            except Exception as e:
                st.error(f"Failed to generate PDF: {e}")
        else:
            response = call_agent(multimodal_agent, str(temp_pdf_path))
            if response is None:
                st.info("Agent not available or failed to produce output. Displaying prompt instead.")
                st.subheader("Prepared Prompt")
                st.code(prompt)
            else:
                st.subheader("Generated SOP:")
                st.markdown(response)
        
        # Note: do not delete the file; keep it in temp_files for later inspection
        st.success(f"Uploaded PDF saved to {temp_pdf_path}")
