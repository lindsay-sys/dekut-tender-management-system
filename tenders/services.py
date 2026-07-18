import fitz  
import json
import google.generativeai as genai
from django.db.models import Avg
from django.conf import settings
from .models import TenderApplication

genai.configure(api_key="AIzaSyDyvXOMBltQrUZNukhIa6dE0EGlfLLYt3ME")
model = genai.GenerativeModel('gemini-1.5-flash')

def extract_text_from_pdf(file_field):
    text = ""
    if not file_field:
        return ""
    try:
        with file_field.open('rb') as f:
            pdf_data = f.read()
            doc = fitz.open(stream=pdf_data, filetype="pdf")
            for page in doc:
                text += page.get_text()
            doc.close()
    except Exception as e:
        print(f"Error extracting PDF: {e}")
    return text

def get_ai_evaluation(tech_text, exp_text):
    if not tech_text.strip() and not exp_text.strip():
        return 2.0, "No text could be extracted from the uploaded documents."

    prompt = f"""
    You are a professional procurement evaluator. Analyze the following Technical Proposal and Experience Proof.
    
    Technical Proposal Text: {tech_text[:5000]} 
    Experience Proof Text: {exp_text[:5000]}

    Tasks:
    1. Rate the technical quality (methodology, timeline, and compliance) out of 10.
    2. Assess if the experience proof matches the claims.
    3. Return ONLY a JSON object with keys 'score' (float) and 'summary' (string).
    
    Example format: {{"score": 8.5, "summary": "Strong methodology but timeline is tight."}}
    """
    try:
        response = model.generate_content(prompt)
        clean_json = response.text.replace('```json', '').replace('```', '').strip()
        data = json.loads(clean_json)
        return float(data.get('score', 5.0)), data.get('summary', "AI evaluation completed.")
    except Exception as e:
        print(f"AI Error: {e}")
        return 5.0, "AI evaluation failed due to a processing error."

def calculate_relative_budget_score(application):
    tender = application.tender
    avg_bid = TenderApplication.objects.filter(tender=tender).aggregate(Avg('proposed_amount'))['proposed_amount__avg']
    
    if not avg_bid or avg_bid == 0:
        return 5.0 

    vendor_bid = float(application.proposed_amount)
    avg_bid = float(avg_bid)
    
    diff_percent = abs(vendor_bid - avg_bid) / avg_bid
    
    if diff_percent <= 0.10: return 10.0
    elif diff_percent <= 0.25: return 8.0
    elif diff_percent <= 0.50: return 5.0
    else: return 2.0

def run_phase_1_scoring(application_id):
    app = TenderApplication.objects.get(id=application_id)
    
    budget_score = calculate_relative_budget_score(app)
    
    tech_text = extract_text_from_pdf(app.technical_proposal)
    exp_text = extract_text_from_pdf(app.experience_proof)
    
    ai_score, ai_summary = get_ai_evaluation(tech_text, exp_text)
    
    final_score = (float(budget_score) * 0.4) + (float(ai_score) * 0.6)
    
    app.automated_score = round(final_score, 2)
    app.evaluation_feedback = ai_summary
    app.status = TenderApplication.Status.REVIEWED
    app.save()
    
    return final_score