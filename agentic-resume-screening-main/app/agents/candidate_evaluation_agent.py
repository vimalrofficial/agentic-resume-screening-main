from app.resume_screener import evaluate_candidate_fit

def evaluate_candidate(candidate_details: str, jd: str) -> str:
    """
    Evaluate candidate fit using local matching rules.
    """
    try:
        response = evaluate_candidate_fit(candidate_details, jd)
        print("Response from Candidate Evaluation Agent:", response)
        return response
    except Exception as e:
        return {"error": str(e)}
