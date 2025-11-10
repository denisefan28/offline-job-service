"""
Job Registry

Central registry for all job types and their implementations.
"""

import logging
from typing import Dict, Any, Callable, List

logger = logging.getLogger(__name__)


class JobRegistry:
    """Registry for job functions."""
    
    def __init__(self):
        self._jobs = {}
    
    def register(self, job_type: str):
        """
        Decorator to register a job function.
        
        Usage:
            @job_registry.register("my_job")
            def my_job_function(parameters: dict):
                # Job logic here
                return {"status": "success"}
        """
        def decorator(func: Callable):
            self._jobs[job_type] = func
            logger.info(f"✓ Registered job type: {job_type}")
            return func
        return decorator
    
    def get_job(self, job_type: str) -> Callable:
        """
        Get a job function by type.
        
        Args:
            job_type: The job type identifier
        
        Returns:
            Job function
        
        Raises:
            ValueError: If job type doesn't exist
        """
        if job_type not in self._jobs:
            raise ValueError(f"Unknown job type: {job_type}")
        return self._jobs[job_type]
    
    def list_jobs(self) -> List[str]:
        """
        List all registered job types.
        
        Returns:
            List of job type identifiers
        """
        return list(self._jobs.keys())
    
    def job_exists(self, job_type: str) -> bool:
        """
        Check if a job type exists.
        
        Args:
            job_type: The job type identifier
        
        Returns:
            True if job exists, False otherwise
        """
        return job_type in self._jobs


# Global job registry instance
job_registry = JobRegistry()


# ============================================================================
# Example Job Definitions
# ============================================================================

@job_registry.register("example_job")
def example_job(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Example job function for testing.
    
    Args:
        parameters: Dictionary of job parameters
    
    Returns:
        Dictionary with job results
    """
    import time
    from datetime import datetime
    
    job_id = parameters.get('job_id', 'unknown')
    logger.info(f"Starting example job {job_id}")
    
    # Simulate some work
    time.sleep(2)
    
    logger.info(f"Completed example job {job_id}")
    
    return {
        "status": "success",
        "message": "Example job completed successfully",
        "processed_at": datetime.utcnow().isoformat() + "Z",
        "parameters_received": parameters
    }


@job_registry.register("data_processing")
def data_processing_job(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Data processing job example.
    
    Args:
        parameters: Dictionary with 'input_file', 'output_file', etc.
    
    Returns:
        Dictionary with processing results
    """
    import time
    from datetime import datetime
    
    job_id = parameters.get('job_id', 'unknown')
    input_file = parameters.get('input_file', 'input.csv')
    output_file = parameters.get('output_file', 'output.csv')
    
    logger.info(f"Starting data processing job {job_id}")
    logger.info(f"Processing {input_file} -> {output_file}")
    
    # Simulate processing
    time.sleep(5)
    
    logger.info(f"Completed data processing job {job_id}")
    
    return {
        "status": "success",
        "input_file": input_file,
        "output_file": output_file,
        "records_processed": 1000,
        "processed_at": datetime.utcnow().isoformat() + "Z"
    }


@job_registry.register("report_generation")
def report_generation_job(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a report based on parameters.
    
    Args:
        parameters: Dictionary with report configuration
    
    Returns:
        Dictionary with report details
    """
    import time
    from datetime import datetime
    from services.file_manager import save_job_output
    
    job_id = parameters.get('job_id', 'unknown')
    report_type = parameters.get('report_type', 'summary')
    format_type = parameters.get('format', 'pdf')
    
    logger.info(f"Starting report generation job {job_id}")
    logger.info(f"Report type: {report_type}, Format: {format_type}")
    
    # Simulate report generation
    time.sleep(3)
    
    # Create a simple report file
    report_content = f"Report Type: {report_type}\nGenerated: {datetime.utcnow()}\n"
    report_filename = f"report_{job_id}.txt"
    
    save_job_output(job_id, report_filename, report_content.encode('utf-8'))
    
    logger.info(f"Completed report generation job {job_id}")
    
    return {
        "status": "success",
        "report_type": report_type,
        "format": format_type,
        "output_file": report_filename,
        "generated_at": datetime.utcnow().isoformat() + "Z"
    }


@job_registry.register("email_notification")
def email_notification_job(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Send email notification.
    
    Args:
        parameters: Dictionary with email details (to, subject, body)
    
    Returns:
        Dictionary with email sending result
    """
    import time
    from datetime import datetime
    
    job_id = parameters.get('job_id', 'unknown')
    to = parameters.get('to', 'recipient@example.com')
    subject = parameters.get('subject', 'Notification')
    body = parameters.get('body', '')
    
    logger.info(f"Starting email notification job {job_id}")
    logger.info(f"Sending email to {to}")
    
    # Simulate email sending
    # In production, use smtplib or a service like SendGrid
    time.sleep(1)
    
    logger.info(f"Completed email notification job {job_id}")
    
    return {
        "status": "success",
        "to": to,
        "subject": subject,
        "sent_at": datetime.utcnow().isoformat() + "Z"
    }


# Add your custom job definitions here following the same pattern:
#
# @job_registry.register("your_job_type")
# def your_job_function(parameters: Dict[str, Any]) -> Dict[str, Any]:
#     """
#     Your job description.
#     
#     Args:
#         parameters: Job parameters
#     
#     Returns:
#         Job results
#     """
#     # Your job logic here
#     return {"status": "success"}
