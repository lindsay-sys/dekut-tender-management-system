from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail

@receiver(post_save, sender='tenders.ProjectTask')
def notify_vendor_task_approved(sender, instance, **kwargs):
    """Phase 4: Notify vendor to upload invoice when project is complete"""
    project = instance.project
    
    if project.status == 'COMPLETED' and instance.is_finished:
        if not hasattr(project, 'final_invoice') or not project.final_invoice:
            subject = f"Action Required: Upload Final Invoice - {project.tender.reference_no}"
            message = (
                f"Hello {project.awarded_to.username},\n\n"
                f"All milestones for the project '{project.tender.title}' have been approved.\n"
                f"Please log in to the portal and upload your final invoice to initiate the payment process.\n\n"
                f"Regards,\nFinance Department"
            )
            send_mail(subject, message, 'finance@dekut.ac.ke', [project.awarded_to.email], fail_silently=True)