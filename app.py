"""
Data Service Application - Main Entry Point

A lightweight Flask-based data service for asynchronous job execution,
scheduled tasks, file management, and SharePoint integration.
"""

import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS

# Import routes
from routes import jobs, schedules, sharepoint

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create Flask application
app = Flask(__name__)
CORS(app)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
app.config['JSON_SORT_KEYS'] = False

# Register blueprints
app.register_blueprint(jobs.bp)
app.register_blueprint(schedules.bp)
app.register_blueprint(sharepoint.bp)


@app.route('/', methods=['GET'])
def index():
    """Root endpoint with API information."""
    return jsonify({
        "name": "Data Service API",
        "version": "1.0.0",
        "status": "running",
        "documentation": {
            "health": "GET /health",
            "jobs": {
                "submit": "POST /api/v1/jobs",
                "status": "GET /api/v1/jobs/{job_id}/status",
                "logs": "GET /api/v1/jobs/{job_id}/logs",
                "list_files": "GET /api/v1/jobs/{job_id}/files",
                "download": "GET /api/v1/jobs/{job_id}/files/{filename}"
            },
            "schedules": {
                "create": "POST /api/v1/jobs/schedule",
                "list": "GET /api/v1/jobs/schedule",
                "get": "GET /api/v1/jobs/schedule/{schedule_id}",
                "update": "PUT /api/v1/jobs/schedule/{schedule_id}",
                "delete": "DELETE /api/v1/jobs/schedule/{schedule_id}"
            },
            "sharepoint": {
                "transfer": "POST /api/v1/sharepoint/transfer"
            }
        },
        "authentication": {
            "api_token": "X-API-Token: <token>",
            "bearer": "Authorization: Bearer <microsoft_token>"
        }
    }), 200


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    from services.status_tracker import get_health_status
    health_status = get_health_status()
    status_code = 200 if health_status["status"] == "healthy" else 503
    return jsonify(health_status), status_code


@app.errorhandler(400)
def bad_request(error):
    """Handle 400 Bad Request errors."""
    from datetime import datetime
    return jsonify({
        "error": {
            "code": "BAD_REQUEST",
            "message": str(error),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    }), 400


@app.errorhandler(404)
def not_found(error):
    """Handle 404 Not Found errors."""
    from datetime import datetime
    return jsonify({
        "error": {
            "code": "NOT_FOUND",
            "message": "Resource not found",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 Internal Server Error."""
    from datetime import datetime
    logger.error(f"Internal server error: {error}", exc_info=True)
    return jsonify({
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "Internal server error",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    }), 500


def initialize_app():
    """Initialize application components."""
    # Create required directories
    os.makedirs('logs', exist_ok=True)
    os.makedirs('outputs', exist_ok=True)
    
    # Initialize Redis connection
    from services.job_executor import redis_conn, job_queue
    
    logger.info("=" * 60)
    logger.info("Data Service Application Starting")
    logger.info("=" * 60)
    
    if redis_conn:
        try:
            redis_conn.ping()
            workers = redis_conn.scard('rq:workers')
            logger.info(f"✓ Redis connected")
            logger.info(f"✓ Workers: {workers}")
        except Exception as e:
            logger.error(f"✗ Redis connection error: {e}")
    else:
        logger.error("✗ Redis not initialized")
    
    # Load job registry
    from jobs import registry
    job_types = registry.job_registry.list_jobs()
    logger.info(f"✓ Registered job types: {', '.join(job_types)}")
    
    logger.info("=" * 60)


if __name__ == '__main__':
    # Initialize application
    initialize_app()
    
    # Get configuration
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'production') == 'development'
    
    logger.info(f"Starting server on {host}:{port} (debug={debug})")
    
    # Run the application
    app.run(host=host, port=port, debug=debug)
