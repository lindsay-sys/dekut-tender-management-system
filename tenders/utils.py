import requests
from requests.auth import HTTPBasicAuth
from django.conf import settings

def get_mpesa_token():
    url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    try:
        response = requests.get(url, auth=HTTPBasicAuth(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET))
        response.raise_for_status()
        return response.json().get('access_token')
    except Exception as e:
        print(f"M-Pesa Token Error: {e}")
        return None

def initiate_b2c_payment(phone_no, amount, remarks):
    token = get_mpesa_token()
    if not token: return {"Error": "Authentication Failed"}

    headers = {"Authorization": f"Bearer {token}"}
    
    if phone_no.startswith('0'):
        phone_no = '254' + phone_no[1:]
    elif phone_no.startswith('+'):
        phone_no = phone_no[1:]

    payload = {
        "InitiatorName": settings.MPESA_INITIATOR_NAME,
        "SecurityCredential": settings.MPESA_SECURITY_CREDENTIAL,
        "CommandID": "BusinessPayment",
        "Amount": int(amount), 
        "PartyA": settings.MPESA_SHORTCODE, 
        "PartyB": phone_no,
        "Remarks": remarks[:20],
        "QueueTimeOutURL": settings.MPESA_CALLBACK_BASE + "/mpesa/b2c/timeout/",
        "ResultURL": settings.MPESA_CALLBACK_BASE + "/mpesa/b2c/result/",
        "Occasion": "WorkMilestone"
    }
    
    url = "https://sandbox.safaricom.co.ke/mpesa/b2c/v1/paymentrequest"
    response = requests.post(url, json=payload, headers=headers)
    return response.json()

def initiate_b2b_payment(receiver_shortcode, amount, remarks):
    token = get_mpesa_token()
    if not token: return {"Error": "Authentication Failed"}

    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "Initiator": settings.MPESA_INITIATOR_NAME,
        "SecurityCredential": settings.MPESA_SECURITY_CREDENTIAL,
        "CommandID": "BusinessToBusinessTransfer",
        "SenderIdentifierType": "4", 
        "RecieverIdentifierType": "4", 
        "Amount": int(amount),
        "PartyA": settings.MPESA_SHORTCODE,
        "PartyB": receiver_shortcode,
        "AccountReference": "TenderPayment",
        "Remarks": remarks[:20],
        "QueueTimeOutURL": settings.MPESA_CALLBACK_BASE + "/mpesa/b2b/timeout/",
        "ResultURL": settings.MPESA_CALLBACK_BASE + "/mpesa/b2b/result/"
    }

    url = "https://sandbox.safaricom.co.ke/mpesa/b2b/v1/paymentrequest"
    response = requests.post(url, json=payload, headers=headers)
    return response.json()