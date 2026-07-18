from django import forms
from django.contrib.auth.models import User
from .models import Tender, TenderApplication, VendorProfile, Skill

class RegistrationForm(forms.ModelForm):
  password = forms.CharField(
    widget=forms.PasswordInput(attrs={
      "placeholder": "Enter password",
      "class": "form-control"
      })
    )
  confirm_password = forms.CharField(
    widget=forms.PasswordInput(attrs={
      "placeholder": "Confirm password",
      "class": "form-control"
      })
    )

  class Meta:
    model = User
    fields = ["username", "email", "password"]
    widgets = {
       "username": forms.TextInput(attrs={"class": "form-control"}),
       "email": forms.EmailInput(attrs={"class": "form-control"}),
    }

  def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with this email address already exists.")
        return email  

  def clean(self):
    cleaned = super().clean()
    p1 = cleaned.get("password")
    p2 = cleaned.get("confirm_password")


    if p1 != p2:
      raise forms.ValidationError("Passwords do not match.")
    

    return cleaned
  
  def save(self, commit=True):
    user = super().save(commit=False)
    user.set_password(self.cleaned_data["password"])

    if commit:
      user.save()

    return user
  
class TenderForm(forms.ModelForm):   
   class Meta:
      model = Tender
      fields = [
         "reference_no",
         "title",
         "description",
         "mandatory_keywords",  
         "max_weeks_allowed",   
         "category",
         "budget_max",
         "opening_date",
         "closing_date",
         "document",
         "min_years_experience",
         "min_rating_required"
      ]  

      widgets = {
        "opening_date": forms.DateTimeInput(
          attrs={"type": "datetime-local", "class": "form-control"}
          ),
        "closing_date": forms.DateTimeInput(
          attrs={"type": "datetime-local", "class": "form-control"}
          ),
        "description": forms.Textarea(
          attrs={"rows": 4, "class": "form-control"}
          ),
        "mandatory_keywords": forms.Textarea(
          attrs={"rows": 2, "class": "form-control", "placeholder": "iCore7, 16GB RAM, 512GB SSD"}
          ),
        "max_weeks_allowed": forms.NumberInput(attrs={"class": "form-control"}),
        "title": forms.TextInput(attrs={"class": "form-control"}),
        "reference_no": forms.TextInput(attrs={"class": "form-control"}),
        "category": forms.Select(attrs={"class": "form-select"}),
        "budget_max": forms.NumberInput(attrs={
            "class": "form-control", 
            "placeholder": "Enter maximum budget in KES"
        }),
        "document": forms.ClearableFileInput(attrs={"class": "form-control"}),
        "min_years_experience": forms.NumberInput(attrs={"class": "form-control"}),
        "min_rating_required": forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}),
      }

   def clean(self):
      cleaned = super().clean()
      opening = cleaned.get("opening_date")  
      closing = cleaned.get("closing_date")

      if opening and closing and closing <= opening:
          raise forms.ValidationError(
             "Closing date must be later than opening date."
          )
      return cleaned


class VendorProfileForm(forms.ModelForm):
    class Meta:
        model = VendorProfile
        fields = [
            'full_name', 'business_name', 'id_number', 'home_address',
            'business_reg_no', 'kra_pin', 'email', 'contact_phone', 'payment_mode',
            'phone_no', 'till_number', 'bank_name', 'bank_branch', 
            'bank_account_no', 'bank_account_name', 'paypal_email', 
            'tax_compliance_cert', 'skills', 'custom_skills', 
            'experience_years', 'passport_photo'
        ]
        
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your full name'}),
            'business_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Legal Business Name'}),
            'id_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 12345678'}),
            'home_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Street, City, Building...'}),
            
            'business_reg_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., CPR/2024/123456'}),
            'kra_pin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., P051234567X'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'company@example.com'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Personal Phone (e.g. 0712...) '}),
            
            'payment_mode': forms.Select(attrs={'class': 'form-select'}),
            
            'phone_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07xxxxxxxx'}),
            'till_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 123456'}),
            
            'bank_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., KCB Bank'}),
            'bank_branch': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Nyeri Branch'}),
            'bank_account_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Account Number'}),
            'bank_account_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Exact Account Holder Name'}),
            
            'paypal_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'paypal@example.com'}),
            
            'tax_compliance_cert': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'skills': forms.CheckboxSelectMultiple(),
            'experience_years': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'custom_skills': forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Specify custom expertise..."}),
            'passport_photo': forms.FileInput(attrs={'accept': 'image/*', 'class': 'form-control'}),
        }

    def clean(self):
        cleaned = super().clean()
        mode = cleaned.get("payment_mode")
        
        if mode == 'BANK':
            bank_fields = ['bank_name', 'bank_account_no', 'bank_account_name']
            for field in bank_fields:
                if not cleaned.get(field):
                    self.add_error(field, f'This field is required for Bank transfers.')
        

        if mode == 'PAYPAL' and not cleaned.get('paypal_email'):
            self.add_error('paypal_email', 'Please provide your PayPal email address.')

        if mode == 'INDIVIDUAL' and not cleaned.get("phone_no"):
            self.add_error('phone_no', 'Individual vendors must provide an M-Pesa phone number.')
        
        if mode == 'BUSINESS' and not cleaned.get("till_number"):
            self.add_error('till_number', 'Business vendors must provide a Till/Paybill number.')

        skills = cleaned.get("skills")
        custom = cleaned.get("custom_skills")
        try:
            other_skill = Skill.objects.filter(name__iexact="Other").first()
            if other_skill:
                other_selected = other_skill in skills if skills else False
                if other_selected and not custom:
                    self.add_error('custom_skills', 'Please specify expertise for "Other".')
                if custom and not other_selected:
                    self.add_error('skills', 'Please select "Other" for custom expertise.')
                if not cleaned.get("contact_phone"):
                    self.add_error('contact_phone', 'Please provide a personal contact number.')    
        except Exception:
            pass
            
        return cleaned

class TenderApplicationForm(forms.ModelForm):
    class Meta:
        model = TenderApplication
        fields = [
            'proposed_amount', 
            'timeline_weeks', 
            'proposal_summary', 
            'technical_proposal', 
            'technical_specs', 
            'financial_schedule', 
            'financial_summary_text', 
            'experience_proof', 
            'declaration_accepted'
        ]
        widgets = {
            'proposed_amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}),
            'timeline_weeks': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Duration in weeks (e.g. 4)'}),
            'proposal_summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Outline your submission...'}),
            'technical_specs': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 4, 
                'placeholder': 'PASTE SUMMARY: List specific brands, models, or standards here.'
            }),
            'financial_summary_text': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 4, 
                'placeholder': 'PASTE SUMMARY: List line-item costs. Total must match your bid amount above.'
            }),
            'technical_proposal': forms.FileInput(attrs={'class': 'form-control'}),
            'financial_schedule': forms.FileInput(attrs={'class': 'form-control'}),
            'experience_proof': forms.FileInput(attrs={'class': 'form-control'}),
            'declaration_accepted': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }