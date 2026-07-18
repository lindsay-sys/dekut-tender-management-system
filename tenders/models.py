from django.db import models
from django.db.models import Avg
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone
from django.core.validators import FileExtensionValidator, MinValueValidator, MaxValueValidator

User = get_user_model()


class Vendor(models.Model):
  name= models.CharField(max_length=150)
  email = models.EmailField(unique=True)
  phone = models.CharField(max_length=20,blank=True)
  address = models.CharField(max_length=255,blank=True)
  rating= models.DecimalField(max_digits=3,decimal_places=2, default=0)
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return self.name  


class Category(models.Model):
  name = models.CharField(max_length=100, unique=True)

  class Meta:
    verbose_name_plural = "categories"

  def __str__(self):
    return self.name


class Tender(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed" 
        AWARDED = "AWARDED", "Awarded"
        CANCELLED = "CANCELLED", "Cancelled"
        EXPIRED = "EXPIRED", "Expired (No Applicants)"

    reference_no = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=200)
    category = models.ForeignKey('Category', on_delete=models.SET_NULL, null=True, related_name="tenders")
    description = models.TextField(blank=True)
    
    mandatory_keywords = models.TextField(blank=True, null=True, help_text="Enter terms separated by commas.")
    max_weeks_allowed = models.PositiveIntegerField(default=12)
    
    document = models.FileField(upload_to="tender_documents/%Y/%m/%d/", null=True, blank=True)
    required_skills = models.ManyToManyField('Skill', related_name="tenders_required", blank=True)
    min_years_experience = models.PositiveIntegerField(default=0)
    min_rating_required = models.DecimalField(max_digits=3, decimal_places=2, default=0, null=True, blank=True)
    
    opening_date = models.DateTimeField()
    closing_date = models.DateTimeField()
    
    budget_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_expired(self):
        return timezone.now() > self.closing_date

    def check_and_update_status(self):
        if self.status == self.Status.OPEN and self.is_expired: 
            if self.applications.count() == 0:
                self.status = self.Status.EXPIRED
            else:
                self.status = self.Status.CLOSED
            self.save()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference_no} - {self.title}"


class Bid(models.Model):
  class Status(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACCEPTED = "ACCEPTED", "Accepted"
    REJECTED = "REJECTED", "Rejected"


  tender = models.ForeignKey(
    Tender, on_delete=models.CASCADE, related_name="bids"
    )
  vendor = models.ForeignKey(
    Vendor, on_delete=models.CASCADE, related_name="bids"
    )
  amount = models.DecimalField(max_digits=12, decimal_places=2)
  proposal = models.TextField(blank=True)
  status = models.CharField(
    max_length=20, choices=Status.choices, default=Status.PENDING
    )
  submitted_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    unique_together = ("tender","vendor")
    ordering = ["-submitted_at"]

  def __str__(self):
    return f"Bid by {self.vendor} on {self.tender}"   


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name   

class VendorProfile(models.Model):

    @property
    def average_rating(self): 
        from django.db.models import Avg
        avg = self.ratings.aggregate(Avg('score'))['score__avg']
        return round(avg, 1) if avg else 3.0

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=255, blank=True, null=True)
    business_name = models.CharField(max_length=255, blank=True, null=True)
    home_address = models.TextField(blank=True, null=True)
    id_number = models.CharField(max_length=20, blank=True, null=True)
    passport_photo = models.ImageField(upload_to='vendors/photos/', blank=True, null=True)
    contact_phone = models.CharField(max_length=15, blank=True, null=True, help_text="Personal/Official contact number")
    
    PAYMENT_CHOICES = [
        ('INDIVIDUAL', 'Individual (M-Pesa Phone)'),
        ('BUSINESS', 'Business (M-Pesa Till/Paybill)'),
        ('BANK', 'Bank Transfer'),
        ('PAYPAL', 'PayPal'), 
    ]

    email = models.EmailField(max_length=255, blank=True, null=True)
    phone_no = models.CharField(max_length=15, blank=True, null=True)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='INDIVIDUAL')
    
    till_number = models.CharField(max_length=15, blank=True, null=True)


    bank_name = models.CharField(max_length=100, blank=True, null=True)
    bank_branch = models.CharField(max_length=100, blank=True, null=True)
    bank_account_no = models.CharField(max_length=50, blank=True, null=True)
    bank_account_name = models.CharField(max_length=255, blank=True, null=True)
    
    paypal_email = models.EmailField(max_length=255, blank=True, null=True)

    business_reg_no = models.CharField(max_length=50, blank=True)
    kra_pin = models.CharField(max_length=20, blank=True)
    tax_compliance_cert = models.FileField(upload_to="compliance/%Y/", blank=True, null=True)

    categories = models.ManyToManyField('Category', blank=True, related_name="vendors")
    skills = models.ManyToManyField('Skill', blank=True)           
    custom_skills = models.TextField(blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    has_seen_profile_prompt = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_fully_complete(self):
        required_fields = [
            self.full_name,
            self.business_name,
            self.home_address,
            self.id_number,
            self.contact_phone,
            self.phone_no,
            self.email,
            self.business_reg_no,
            self.kra_pin,
        ]
        
        if not all(field for field in required_fields):
            return False            
        if self.payment_mode == 'BANK':
            if not all([self.bank_name, self.bank_account_no, self.bank_branch]):
                return False
        elif self.payment_mode == 'BUSINESS':
            if not self.till_number:
                return False
        elif self.payment_mode == 'PAYPAL':
            if not self.paypal_email:
                return False
        
        return True

    def __str__(self):
        return f"{self.user.username} Vendor Profile"

class TenderApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        REVIEWED = "REVIEWED", "Reviewed" 
        SHORTLISTED = "SHORTLISTED", "Shortlisted" 
        REJECTED = "REJECTED", "Rejected"
        ACCEPTED = "ACCEPTED", "Accepted" 

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    vendor = models.ForeignKey('VendorProfile', on_delete=models.SET_NULL, null=True, blank=True, related_name="applications")

    proposed_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Total bid amount in KES")
    timeline_weeks = models.PositiveIntegerField(default=1, help_text="Estimated weeks to complete the project")
    
    technical_specs = models.TextField(blank=True, null=True, help_text="Searchable technical specs summary")
    financial_summary_text = models.TextField(blank=True, null=True, help_text="Itemized breakdown for integrity check")
    
    proposal_summary = models.TextField(null=True, blank=True, help_text="Briefly summarize your value proposition")

    technical_proposal = models.FileField(upload_to='applications/technical/', validators=[FileExtensionValidator(allowed_extensions=['pdf', 'docx', 'zip'])], null=True, blank=True)
    financial_schedule = models.FileField(upload_to='applications/financial/', validators=[FileExtensionValidator(allowed_extensions=['pdf', 'xlsx', 'zip'])], null=True, blank=True)
    experience_proof = models.FileField(upload_to='applications/experience/', validators=[FileExtensionValidator(allowed_extensions=['pdf'])], null=True)

    automated_score = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, help_text="Total score out of 100")
    technical_score = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, help_text="Keyword match score out of 35")
    evaluation_feedback = models.TextField(blank=True, null=True, help_text="Reasons for Phase 1 rejection or Phase 2 scoring details")

    declaration_accepted = models.BooleanField(default=False, help_text="Vendor must check this to certify information is true")
    admin_remarks = models.TextField(blank=True, null=True, help_text="Manual notes from Admin if needed")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tender", "applicant")
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"Application by {self.applicant.username} for {self.tender.reference_no}"
    
    def get_realtime_score(self):
        """
        Allows the template to call {{ applicant.get_realtime_score }} 
        to ensure the Admin never sees an old/stale percentage.
        """
        from .views import calculate_application_score
        return calculate_application_score(self, self.tender)
    

class Project(models.Model):
    class ProjectStatus(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        AWAITING_PAYMENT = 'AWAITING_PAYMENT', 'Awaiting Final Payment'
        COMPLETED = 'COMPLETED', 'Completed'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        PENDING_PAYMENT = 'PENDING_PAYMENT', 'Pending Payment'
        PAID = 'PAID', 'Paid'
        CLOSED = 'CLOSED', 'Closed'

    CLOSURE_CHOICES = [
        ('SUCCESS', 'Completed Successfully'),
        ('ABANDONED', 'Abandoned by Vendor'),
    ]
    closure_type = models.CharField(max_length=20, choices=CLOSURE_CHOICES, default='SUCCESS')    

    tender = models.OneToOneField('Tender', on_delete=models.CASCADE, related_name='project')
    awarded_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='projects') 
    application = models.OneToOneField('TenderApplication', on_delete=models.CASCADE)
    start_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=ProjectStatus.choices, default=ProjectStatus.ACTIVE)
    contract_value = models.DecimalField(max_digits=12, decimal_places=2)
    completion_date = models.DateTimeField(null=True, blank=True)
    is_advance_paid = models.BooleanField(default=False)
    
    final_invoice = models.FileField(
        upload_to="invoices/%Y/", 
        null=True, blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])]
    )

    university_rating = models.PositiveSmallIntegerField(
        null=True, 
        blank=True, 
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Vendor rating of the university (1-5 stars)"
    )
    university_feedback = models.TextField(
        null=True, 
        blank=True, 
        help_text="Optional comments from the vendor about the procurement process"
    )
    rating_submitted_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Project: {self.tender.title} - {self.awarded_to.username}"


class CategoryMilestone(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="predefined_milestones")
    title = models.CharField(max_length=200)
    description = models.TextField()
    allocated_percentage = models.IntegerField(help_text="Percentage of total contract value (e.g., 20)")
    order = models.PositiveIntegerField(default=1, help_text="The sequence of the milestone")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.category.name} - {self.title} ({self.allocated_percentage}%)"

class ProjectTask(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending Submission'),
        ('REVIEW', 'Under Review'),
        ('REVISION', 'Revision Required'),
        ('COMPLETED', 'Approved & Finished'),
        ('PAID', 'Payment Processed'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    description = models.TextField()
    is_finished = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    allocated_percentage = models.IntegerField(default=0) 
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    evidence = models.FileField(upload_to="project_evidence/", null=True, blank=True)
    admin_feedback = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def previous_task_completed(self):
        prev_task = ProjectTask.objects.filter(project=self.project, id__lt=self.id).order_by('-id').first()
        return prev_task.is_finished if prev_task else True

    def __str__(self):
        return f"{self.project.tender.reference_no} - {self.title}"
    
    
class VendorRating(models.Model):
    tender = models.OneToOneField('Tender', on_delete=models.CASCADE)
    
    vendor = models.ForeignKey(VendorProfile, on_delete=models.CASCADE, related_name='ratings')
    
    score = models.PositiveSmallIntegerField(
        choices=[(1, '1 Star'), (2, '2 Stars'), (3, '3 Stars'), (4, '4 Stars'), (5, '5 Stars')]
    )
    
    review = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rating for {self.vendor.full_name} - {self.score} Stars"