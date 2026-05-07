from app.resume_screener import parse_job_description_text

def analyze_jd(text: str) -> str:
    """
    Extract job description details using local heuristics.
    """
    try:
        response = parse_job_description_text(text)
        print("Response from JD Extractor Agent:", response)
        return response
    except Exception as e:
        return {"error": str(e)}
