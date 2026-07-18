from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .utils import initiate_b2c_payment, initiate_b2b_payment 
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.urls import reverse
from django.db import transaction
from .services import run_phase_1_scoring 
from django.core.mail import send_mail
from django.db.models import Q
from decimal import Decimal
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
import re


from .models import Tender, TenderApplication, VendorProfile, Vendor, Project, ProjectTask, VendorRating, CategoryMilestone
from .forms import RegistrationForm, TenderForm, TenderApplicationForm, VendorProfileForm


def clean_phone(phone):
    phone = str(phone).strip()
    if phone.startswith('0'):
        return '254' + phone[1:]
    if phone.startswith('+'):
        return phone[1:]
    return phone


def index(request):
    return render(request, "tenders/index.html")

@login_required
def tender_list(request):
    now = timezone.now()
    tenders = Tender.objects.filter(
        status=Tender.Status.OPEN,
        opening_date__lte=now,
        closing_date__gte=now
    ).order_by("closing_date")

    return render(request, "tenders/tender_list.html", {
        "tenders": tenders,
        })

@login_required
def my_applications(request):
    applications = TenderApplication.objects.filter(
        applicant=request.user
    ).select_related("tender").order_by("-submitted_at")

    return render(
        request, 
        "tenders/my_applications.html",
        {"applications": applications}   
                    )

def profile(request):
    profile, created = VendorProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = VendorProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            vendor = form.save(commit=False)
            vendor.completed = True
            vendor.has_seen_profile_prompt = True
            vendor.save()
            form.save_m2m()

            messages.success(request, "Profile saved successfully.")

            
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect("index")
    else:
        form = VendorProfileForm(instance=profile)

    return render(request, "tenders/profile.html", {
        "form": form,
        "profile": profile
    })

@login_required
def update_profile(request):
    profile, created = VendorProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = VendorProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            profile = form.save()
            
            form.save_m2m() 
            
            messages.success(request, "Profile updated successfully!")
            return redirect('profile_view')
    else:
        form = VendorProfileForm(instance=profile)
    
    return render(request, 'profile_form.html', {'form': form})


def contact(request):
    return render(request, "tenders/contact.html")

def reports(request):
    return render(request, "tenders/reports.html")

def suppliers(request):
    return render(request, "tenders/suppliers.html")

def payments(request):
    return render(request, "tenders/payments.html")

def register_view(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created successfully. You may now log in")
            return redirect("login")
        
        messages.error(request,"Please correct the errors below.")


    else:
        form = RegistrationForm()

    return render(request, "tenders/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
    
        if user is None:
            messages.error(request, "Invalid username or password.")
            return redirect("login")
        
        if not user.is_active:
            messages.error(request, "This account has been disabled.")
            return redirect("login")
        
        login(request, user)

        profile, created = VendorProfile.objects.get_or_create(user=user)

        if not profile.has_seen_profile_prompt:
                return redirect("profile")
            

        return redirect("index")
    
    return render(request, "tenders/login.html")
        

@login_required
def logout_view(request):
    system_messages = messages.get_messages(request)
    for message in system_messages:
        pass
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect("login")  


@staff_member_required
def admin_dashboard(request):

    tenders = Tender.objects.filter(
        status__in=['OPEN', 'AWARDED']
    ).order_by("-opening_date")
    

    unfilled_tenders = Tender.objects.filter(
        closing_date__lt=timezone.now(),
        applications__isnull=True,
        status='OPEN'
    )

    return render(request, "tenders/admin_dashboard.html", {
        "tenders": tenders,
        "unfilled_tenders": unfilled_tenders
    })

def is_staff(user):
    return user.is_staff

@staff_member_required
def archive_empty_tender(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    

    if tender.applications.count() == 0:
        tender.status = 'CLOSED' 
        tender.save()
        messages.success(request, f"Tender {tender.reference_no} has been moved to History.")
    else:
        messages.error(request, "Cannot archive a tender that has active applications.")
        
    return redirect('admin_dashboard')   


@login_required
@staff_member_required
def create_tender(request):
    if request.method == "POST":
        form = TenderForm(request.POST, request.FILES)
        if form.is_valid():
            tender = form.save(commit=False)
            tender.created_by = request.user
            tender.status = Tender.Status.OPEN
            tender.save()
            form.save_m2m()
            messages.success(request, "Tender created successfully!")
            return redirect("tender_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = TenderForm()

    return render(request, "tenders/create_tender.html", {"form": form})


@staff_member_required
def edit_tender(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    
    if request.method == 'POST':
        form = TenderForm(request.POST, request.FILES, instance=tender)
        if form.is_valid():
            updated_tender = form.save(commit=False)
            
            if updated_tender.closing_date > timezone.now():
                updated_tender.status = 'OPEN'
                messages.success(request, f"Tender {tender.reference_no} has been re-published successfully!")
            else:
                messages.success(request, "Tender details updated.")
            
            updated_tender.save()
            form.save_m2m() 
            return redirect('admin_dashboard')
    else:
        form = TenderForm(instance=tender)
    
    return render(request, 'tenders/edit_tender.html', {'form': form, 'tender': tender})


@staff_member_required
@require_POST
def tender_action(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    action = request.POST.get("action")

    if action == "open":
        tender.status = Tender.Status.OPEN
        tender.save()
        messages.success(request, f"{tender.reference_no} is now Open.")

    elif action == "close":
        tender.status = Tender.Status.CLOSED
        tender.save()
        messages.success(request, f"{tender.reference_no} is now Closed")

    elif action == "cancel":
        ref_no = tender.reference_no
        tender.delete()
        messages.success(request, f"{tender.reference_no} has been deleted.")
        return redirect("admin_dashboard")
    
    else:
        messages.error(request, "Unknown action.")

    return redirect("admin_dashboard")                    
        

def tender_detail(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    now = timezone.now()
    is_open = tender.status == Tender.Status.OPEN and tender.closing_date >= now

    user_has_applied = False
    profile_complete = False
    
    if request.user.is_authenticated:

        user_has_applied = TenderApplication.objects.filter(
            tender=tender, applicant=request.user
        ).exists()
        
        try:
            profile = VendorProfile.objects.get(user=request.user)
            profile_complete = profile.completed
        except VendorProfile.DoesNotExist:
            profile_complete = False

    return render(request, "tenders/tender_detail.html", {
        "tender": tender,
        "user_has_applied": user_has_applied,
        "profile_complete": profile_complete, 
        "is_open": is_open,
    })    

@login_required
def apply_tender(request, tender_id):
    if request.user.is_staff:
        messages.error(request, "Staff cannot submit tender applications.")
        return redirect("tender_detail", tender_id=tender_id)
    
    profile = get_object_or_404(VendorProfile, user=request.user)
    
    if not profile.is_fully_complete:
        messages.error(request, "CRITICAL: Your profile is incomplete. You cannot apply for tenders.")
        return redirect("profile")
    
    tender = get_object_or_404(Tender, id=tender_id)
    now = timezone.now()

    if not (tender.status == Tender.Status.OPEN and tender.closing_date >= now):
        messages.error(request, "This tender is not open for applications.")
        return redirect("tender_detail", tender_id=tender.id)
    
    if TenderApplication.objects.filter(tender=tender, applicant=request.user).exists():
        messages.info(request, "You have already applied for this tender.")
        return redirect("tender_detail", tender_id=tender.id)
    
    if request.method == "POST":
        form = TenderApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            app = form.save(commit=False)
            app.tender = tender
            app.applicant = request.user
            
            app.vendor = profile 

            app.status = TenderApplication.Status.PENDING
            app.save()
            
            messages.success(request, "Application submitted successfully! Your bid is now pending Phase 1 Review.")
            return redirect("tender_detail", tender_id=tender.id)
    else:
        form = TenderApplicationForm()

    return render(request, "tenders/apply_tender.html", {
        "form": form,
        "tender": tender
    })


@login_required
def my_applications(request):
    applications = TenderApplication.objects.filter(
        applicant=request.user
    ).exclude(
        project__status='CLOSED'
    ).order_by('-submitted_at')

    return render(request, 'tenders/my_applications.html', {
        'applications': applications
    })



@staff_member_required
def applications_list(request):
    """
    Main Engine View: Lists tenders and ensures AWARDED tenders remain visible
    so that the Admin can see final scores and feedback.
    """
    now = timezone.now()
    Tender.objects.filter(status='OPEN', closing_date__lte=now).update(status='CLOSED')
    
    tenders = Tender.objects.filter(
        applications__isnull=False
    ).exclude(
        status='CANCELLED' 
    ).prefetch_related(
        'applications__applicant__vendorprofile'
    ).distinct().order_by("-created_at")

    return render(request, "tenders/admin_application.html", {"tenders": tenders})


@staff_member_required
def application_action(request, app_id):
    app = get_object_or_404(TenderApplication, id=app_id)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "shortlist":
            app.status = TenderApplication.Status.SHORTLISTED
        elif action == "accept":
            app.status = TenderApplication.Status.ACCEPTED
        elif action == "reject":
            app.status = TenderApplication.Status.REJECTED
        else:
            messages.error(request, "Unknown action.")
            return redirect("applications_list")
        app.save()
        messages.success(request, f"Application status updated to {app.get_status_display()}.")
    return redirect("applications_list")  

@staff_member_required
@transaction.atomic
def run_phase_1_eligibility(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    applications = tender.applications.filter(
        status__in=[TenderApplication.Status.PENDING, TenderApplication.Status.REJECTED]
    )

    if not applications.exists():
        messages.info(request, "No applications found to process.")
        return redirect("applications_list")

    min_exp = tender.min_years_experience or 0
    max_budget = tender.budget_max or 999999999 
    
    tender_cat_name = tender.category.name.lower().strip() if tender.category else ""
    tender_keywords = [w for w in tender_cat_name.split() if len(w) > 2]

    passed_count = 0
    rejected_count = 0

    for app in applications:
        try:
            profile = app.applicant.vendorprofile 
        except VendorProfile.DoesNotExist:
            app.status = TenderApplication.Status.REJECTED
            app.evaluation_feedback = "Rejected: No Vendor Profile found."
            app.save()
            rejected_count += 1
            continue

        v_cats = [c.name.lower() for c in profile.categories.all()]
        v_skills = [s.name.lower() for s in profile.skills.all()]
        combined_expertise = " ".join(v_cats + v_skills)

        word_match = any(word in combined_expertise for word in tender_keywords) if tender_keywords else False

        if not word_match:
            app.status = TenderApplication.Status.REJECTED
            app.evaluation_feedback = f"Disqualified: Expertise mismatch."
            app.save()
            rejected_count += 1
            continue

        if profile.experience_years < min_exp:
            app.status = TenderApplication.Status.REJECTED
            app.evaluation_feedback = f"Rejected: Low experience ({profile.experience_years} yrs)."
            app.save()
            rejected_count += 1
            continue

        bid_amount = app.proposed_amount or 0
        if bid_amount > max_budget:
            app.status = TenderApplication.Status.REJECTED
            app.evaluation_feedback = f"Rejected: Bid KES {bid_amount} exceeds budget."
            app.save()
            rejected_count += 1
            continue

        app.status = TenderApplication.Status.REVIEWED
        app.evaluation_feedback = "Phase 1 Passed."
        app.save()
        passed_count += 1

    messages.success(request, f"Phase 1 Complete: {passed_count} Passed.")
    return redirect("applications_list")


@staff_member_required
@transaction.atomic
def run_phase_2_award(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    shortlisted_apps = tender.applications.filter(status=TenderApplication.Status.REVIEWED)

    if not shortlisted_apps.exists():
        messages.error(request, "Process halted: Ensure applicants passed Phase 1 first.")
        return redirect("applications_list")

    for app in shortlisted_apps:
        app.automated_score = calculate_application_score(app, tender)
        app.save()

    winner = shortlisted_apps.order_by('-automated_score', 'submitted_at').first()

    if winner:
        winner.status = TenderApplication.Status.ACCEPTED
        winner.save()
        
        tender.status = Tender.Status.AWARDED
        tender.save()
        
        shortlisted_apps.exclude(id=winner.id).update(
            status=TenderApplication.Status.REJECTED,
            evaluation_feedback="The application was not successful this time."
        )

        project = Project.objects.create(
            tender=tender,
            awarded_to=winner.applicant,
            application=winner,
            contract_value=winner.proposed_amount,
            status=Project.ProjectStatus.ACTIVE
        )

        milestones = CategoryMilestone.objects.filter(category=tender.category)
        for ms in milestones:
            ProjectTask.objects.create(
                project=project,
                title=ms.title,
                description=ms.description,
                allocated_percentage=ms.allocated_percentage,
                amount=(Decimal(ms.allocated_percentage) / Decimal('100')) * winner.proposed_amount
            )
        
        messages.success(request, f"CONTRACT AWARDED! Project created for {winner.applicant.username}")
    
    return redirect("applications_list")


def calculate_application_score(app, tender):
    """
    CENTRALIZED LOGIC: Both the background process and the Modal call THIS.
    """
    total_score = Decimal('0.00')
    profile = app.applicant.vendorprofile
     
    if tender.mandatory_keywords and app.technical_specs:
        required_keywords = [k.strip().lower() for k in tender.mandatory_keywords.split(',') if k.strip()]
        vendor_text = app.technical_specs.lower()
        if required_keywords:
            matches = sum(1 for word in required_keywords if word in vendor_text)
            tech_ratio = Decimal(matches) / Decimal(len(required_keywords))
            total_score += tech_ratio * Decimal('35.0')
    
    all_bids = tender.applications.filter(
        status__in=['REVIEWED', 'ACCEPTED', 'SHORTLISTED']
    ).values_list('proposed_amount', flat=True)
    
    if all_bids:
        lowest_bid = min(all_bids)
        total_score += (Decimal(lowest_bid) / Decimal(app.proposed_amount)) * Decimal('20.0')

    integrity_points = Decimal('0.0')
    if app.financial_summary_text:
        clean_text = app.financial_summary_text.replace(',', '')
        numbers_found = re.findall(r'(\d+(?:\.\d+)?)', clean_text)
        bid_str = str(int(app.proposed_amount)) 
        if any(bid_str in n for n in numbers_found):
            integrity_points = Decimal('10.0')
    total_score += integrity_points

    if tender.min_years_experience > 0:
        exp_ratio = Decimal(profile.experience_years) / Decimal(tender.min_years_experience)
        total_score += min(exp_ratio * Decimal('20.0'), Decimal('20.0'))
    else:
        total_score += Decimal('20.0')

    if tender.max_weeks_allowed:
        max_weeks = Decimal(tender.max_weeks_allowed)
        if app.timeline_weeks <= max_weeks:
            time_score = (Decimal(max_weeks - app.timeline_weeks) / max_weeks) * Decimal('10.0')
            total_score += max(time_score, Decimal('0.0'))

    try:
        raw_val = profile.average_rating 
        raw_rating = Decimal(str(raw_val)) if raw_val else Decimal('3.0')
    except:
        raw_rating = Decimal('3.0')
    total_score += (raw_rating / Decimal('5.0')) * Decimal('5.0')

    return round(total_score, 2)


@staff_member_required
def application_score_details(request, app_id):
    app = get_object_or_404(TenderApplication, id=app_id)
    tender = app.tender
    profile = app.applicant.vendorprofile
    
    fresh_total = calculate_application_score(app, tender)
    app.automated_score = fresh_total
    app.save(update_fields=['automated_score'])

    
    # Technical 
    required = [k.strip().lower() for k in tender.mandatory_keywords.split(',') if k.strip()] if tender.mandatory_keywords else []
    matches = sum(1 for word in required if word in (app.technical_specs or "").lower())
    tech_p = (Decimal(matches) / Decimal(len(required))) * Decimal('35.0') if required else Decimal('0.0')

    # Price 
    all_bids = tender.applications.filter(status__in=['REVIEWED', 'ACCEPTED', 'SHORTLISTED']).values_list('proposed_amount', flat=True)
    lowest_bid = min(all_bids) if all_bids else app.proposed_amount
    price_p = (Decimal(lowest_bid) / Decimal(app.proposed_amount)) * Decimal('20.0')

    # Integrity 
    integrity_p = Decimal('10.0') if app.financial_summary_text and str(int(app.proposed_amount)) in app.financial_summary_text.replace(',', '') else Decimal('0.0')

    # Experience 
    exp_ratio = Decimal(profile.experience_years) / Decimal(tender.min_years_experience) if tender.min_years_experience > 0 else Decimal('1.0')
    exp_points = min(exp_ratio * Decimal('20.0'), Decimal('20.0'))

    # Timeline 
    max_w = Decimal(tender.max_weeks_allowed or 1)
    time_p = max(((max_w - Decimal(app.timeline_weeks)) / max_w) * Decimal('10.0'), Decimal('0.0'))

    # Reputation 
    raw_r = Decimal(str(profile.average_rating or '3.0'))
    rep_p = (raw_r / Decimal('5.0')) * Decimal('5.0')

    context = {
        'app': app,
        'tech': round(tech_p, 2),
        'price': round(price_p, 2),
        'integrity': round(integrity_p, 2),
        'experience': round(exp_points, 2),
        'timeline': round(time_p, 2),
        'reputation': round(rep_p, 2),
        'total': fresh_total, 
    }
    return render(request, 'tenders/score_breakdown_modal.html', context)


@staff_member_required
def close_empty_tender(request, tender_id):
    tender = get_object_or_404(Tender, id=tender_id)
    tender.status = Tender.Status.CLOSED
    tender.save()
    messages.info(request, f"Tender {tender.reference_no} closed (No applicants).")
    return redirect('award_selection')


@login_required
def project_portal(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    if not (request.user.is_staff or request.user == project.awarded_to):
        messages.error(request, "Access Denied.")
        return redirect('index')

    if project.status == Project.ProjectStatus.CLOSED:
        messages.info(request, "This project has been archived.")
        return redirect('tender_history')
        
    tasks = project.tasks.all().order_by('id')
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(is_finished=True)
    
    advance_value = project.contract_value * Decimal('0.10')
    final_balance = project.contract_value * Decimal('0.90')
    
    if project.status == Project.ProjectStatus.CLOSED:
        earned_value = project.contract_value
    elif project.is_advance_paid:
        earned_value = advance_value
    else:
        earned_value = Decimal('0.00')
    
    progress_val = (completed_tasks.count() / total_tasks * 100) if total_tasks > 0 else 0
    
    return render(request, "tenders/project_portal.html", {
        "project": project,
        "tasks": tasks,
        "progress": progress_val,
        "earned_value": earned_value, 
        "advance_value": advance_value,
        "final_balance": final_balance, 
        "remaining_value": project.contract_value - earned_value
    })


@staff_member_required
@transaction.atomic
def pay_advance_10(request, project_id):
    """New view to trigger the manual 10% mobilization payment."""
    project = get_object_or_404(Project, id=project_id)
    
    if project.is_advance_paid:
        messages.info(request, "10% Advance has already been disbursed.")
        return redirect('project_portal', project_id=project.id)

    vendor_profile = project.awarded_to.vendorprofile
    advance_amount = project.contract_value * Decimal('0.10')
    remarks = f"10% Mobilization Advance - Ref: {project.tender.reference_no}"

    try:
        if vendor_profile.payment_mode == 'INDIVIDUAL':
            res = initiate_b2c_payment(vendor_profile.phone_no, advance_amount, remarks)
        else:
            res = initiate_b2b_payment(vendor_profile.till_number, advance_amount, remarks)

        if res.get('ResponseCode') == '0':
            project.is_advance_paid = True
            project.save()
            messages.success(request, f"Mobilization Payment of KES {advance_amount} sent. Vendor portal unlocked.")
        else:
            messages.error(request, f"M-Pesa Error: {res.get('ResponseDescription')}")
    except Exception as e:
        messages.error(request, f"Payment system error: {str(e)}")

    return redirect('project_portal', project_id=project.id)

@staff_member_required
@transaction.atomic
def approve_and_pay_task(request, task_id):
    task = get_object_or_404(ProjectTask, id=task_id)
    project = task.project

    if task.is_finished:
        messages.info(request, "This milestone is already approved.")
        return redirect('project_portal', project_id=project.id)

    task.is_finished = True
    task.status = 'COMPLETED'
    task.save()

    if project.tasks.filter(is_finished=False).count() == 0:
        project.status = Project.ProjectStatus.AWAITING_PAYMENT 
        project.save()
        messages.success(request, "All milestones approved. Project is now awaiting the final 90% settlement.")
    else:
        messages.success(request, f"Milestone '{task.title}' approved.")

    return redirect('project_portal', project_id=project.id)

@staff_member_required
@transaction.atomic
def abandon_project_payout(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    if project.status == Project.ProjectStatus.CLOSED:
        messages.info(request, "Project is already closed.")
        return redirect('project_portal', project_id=project.id)

    project.status = Project.ProjectStatus.CLOSED
    project.closure_type = 'ABANDONED'
    project.save()
    
    tender = project.tender
    tender.status = 'CLOSED'
    tender.save()
    
    messages.error(request, f"Project {tender.reference_no} has been ABANDONED. No further actions possible.")
    return redirect('index')

@login_required
def upload_evidence(request, task_id):
    task = get_object_or_404(ProjectTask, id=task_id)
    project = task.project
    
    if not project.is_advance_paid:
        messages.error(request, "10% mobilization payment required first.")
        return redirect('project_portal', project_id=project.id)

    if request.user != project.awarded_to:
        messages.error(request, "Access Denied.")
        return redirect('project_portal', project_id=project.id)

    if request.method == 'POST':
        evidence_file = request.FILES.get('evidence')
        if evidence_file:
            task.evidence = evidence_file
            task.status = 'REVIEW' 
            task.save()
            messages.success(request, "Evidence submitted. Awaiting Admin review.")
        else:
            messages.error(request, "Please select a file to upload.")
    
        return redirect('project_portal', project_id=project.id)

    return redirect('project_portal', project_id=project.id)


def reject_task(request, task_id):
    if not request.user.is_staff:
        messages.error(request, "Unauthorized access.")
        return redirect('index')

    if request.method == "POST":
        task = get_object_or_404(ProjectTask, id=task_id)
        feedback = request.POST.get('feedback')

        if feedback:
            task.status = 'REVISION'
            task.admin_feedback = feedback
            task.is_finished = False
            task.save()
            
            messages.warning(request, f"Task '{task.title}' sent back for revision.")
        else:
            messages.error(request, "You must provide a reason for rejection.")

    return redirect('project_portal', project_id=task.project.id)

@staff_member_required
@transaction.atomic
def process_final_90_payout(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    if project.tasks.filter(is_finished=False).exists():
        messages.error(request, "Cannot process final payment until all milestones are approved.")
        return redirect('project_portal', project_id=project.id)

    if project.status == Project.ProjectStatus.COMPLETED:
        messages.info(request, "Final 90% has already been processed.")
        return redirect('project_portal', project_id=project.id)

    vendor_profile = project.awarded_to.vendorprofile
    final_amount = project.contract_value * Decimal('0.90')
    remarks = f"90% Final Payout - Ref: {project.tender.reference_no}"

    try:
        if vendor_profile.payment_mode == 'INDIVIDUAL':
            res = initiate_b2c_payment(vendor_profile.phone_no, final_amount, remarks)
        else:
            res = initiate_b2b_payment(vendor_profile.till_number, final_amount, remarks)

        if res.get('ResponseCode') == '0':
            project.status = Project.ProjectStatus.COMPLETED
            project.save()
            messages.success(request, f"Final 90% (KES {final_amount}) sent! You can now Rate & Close the project.")
        else:
            messages.error(request, f"M-Pesa Error: {res.get('ResponseDescription')}")
    except Exception as e:
        messages.error(request, f"Payment system error: {str(e)}")

    return redirect('project_portal', project_id=project.id)


@staff_member_required
def close_project_with_rating(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    if request.method == 'POST':
        score = request.POST.get('score')
        review_text = request.POST.get('review') 

        try:
            vendor_profile = project.awarded_to.vendorprofile 
        except Exception:
            messages.error(request, "Critical Error: Vendor Profile not found.")
            return redirect('project_portal', project_id=project.id)

        VendorRating.objects.create(
            tender=project.tender,
            vendor=vendor_profile,
            score=score,
            review=review_text
        )

        project.status = 'CLOSED'
        project.completion_date = timezone.now()
        project.save()

        tender = project.tender
        tender.status = 'CLOSED'
        tender.save()

        messages.success(request, f"Feedback submitted! Project {tender.reference_no} has been moved to History.")
        return redirect('index') 
    
    return render(request, "tenders/rate_vendor.html", {
        "project": project,
        "tender": project.tender,
        "vendor": project.awarded_to
    })

@login_required
def tender_archive(request):
    overdue_tenders = Tender.objects.filter(
        status=Tender.Status.OPEN, 
        closing_date__lt=timezone.now()
    )
    for tender in overdue_tenders:
        if tender.applications.count() == 0:
            tender.status = Tender.Status.EXPIRED
            tender.save()

    if request.user.is_staff:
        completed = Tender.objects.filter(status=Tender.Status.CLOSED)
        closed_projects = Project.objects.filter(status=Project.ProjectStatus.CLOSED)
        expired = Tender.objects.filter(status=Tender.Status.EXPIRED)
    else:
        completed = Tender.objects.filter(
            status=Tender.Status.CLOSED,
            applications__applicant=request.user
        ).distinct()
        
        closed_projects = Project.objects.filter(
            awarded_to=request.user,
            status=Project.ProjectStatus.CLOSED
        )
        
        expired = [] 

    return render(request, 'tenders/archive.html', {
        'completed': completed,
        'closed_projects': closed_projects, 
        'expired': expired
    })

@csrf_exempt
def mpesa_payment_callback(request):
    try:
        data = json.loads(request.body)
        result = data.get('Result', {})
        
        result_code = result.get('ResultCode')
        result_desc = result.get('ResultDesc')
        originator_id = result.get('OriginatorConversationID')
        
        params = result.get('ResultParameters', {}).get('ResultParameter', [])
        transaction_id = next((item['Value'] for item in params if item['Key'] == 'TransactionID'), "N/A")

        if result_code == 0:
            print(f"Payment SUCCESS! ID: {transaction_id} for Request: {originator_id}")
        else:
            print(f"Payment FAILED: {result_desc} (Code: {result_code})")

    except Exception as e:
        print(f"Callback Parsing Error: {e}")

    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

@login_required
def rate_university(request, project_id):
    project = get_object_or_404(Project, id=project_id, awarded_to=request.user)

    if request.method == "POST":
        rating = request.POST.get('rating')
        feedback = request.POST.get('feedback')

        if rating:
            project.university_rating = int(rating)
            project.university_feedback = feedback
            project.rating_submitted_at = timezone.now()
            
            project.status = Project.ProjectStatus.CLOSED 
            project.save()
            
            messages.success(request, "Project finalized and moved to History. Thank you for your feedback!")
            return redirect('tender_history') 
        else:
            messages.error(request, "Please select a star rating.")

    return redirect('project_portal', project_id=project.id)