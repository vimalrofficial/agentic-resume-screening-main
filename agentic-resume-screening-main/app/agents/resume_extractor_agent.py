from app.resume_screener import parse_resume_text

def analyze_resume(text: str) -> str:
    """
    Extract candidate details from resume text using local heuristics.
    """
    try:
        response = parse_resume_text(text)
        print("Response from Resume Extractor Agent:", response)
        return response
    except Exception as e:
        return {"error": str(e)}
