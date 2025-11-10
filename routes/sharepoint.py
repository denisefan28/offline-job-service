"""
SharePoint Routes

API endpoints for SharePoint file operations.
"""

import logging
from datetime import datetime
from flask import Blueprint, request, jsonify

from middleware.auth import require_auth
from services.sharepoint_client import transfer_file, list_files, download_file, is_configured

logger = logging.getLogger(__name__)

# Create blueprint
bp = Blueprint('sharepoint', __name__, url_prefix='/api/v1/sharepoint')


@bp.route('/transfer', methods=['POST'])
@require_auth
def transfer():
    """
    Transfer a file to SharePoint.
    
    Request Body:
    {
        "source_path": "/data/output/report.xlsx",
        "destination": "https://contoso.sharepoint.com/sites/team/Shared Documents/Reports/",
        "overwrite": false
    }
    
    Returns:
        200 OK with transfer details
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        if 'source_path' not in data or 'destination' not in data:
            return jsonify({
                "error": {
                    "code": "INVALID_PARAMETERS",
                    "message": "Missing required fields: source_path, destination",
                    "timestamp": datetime.utcnow().isoformat() + "Z"
                }
            }), 400
        
        result = transfer_file(
            source_path=data['source_path'],
            destination=data['destination'],
            overwrite=data.get('overwrite', False)
        )
        
        return jsonify(result), 200
        
    except FileNotFoundError as e:
        return jsonify({
            "error": {
                "code": "FILE_NOT_FOUND",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 404
    except RuntimeError as e:
        logger.error(f"✗ SharePoint runtime error: {e}")
        return jsonify({
            "error": {
                "code": "SHAREPOINT_NOT_CONFIGURED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 503
    except Exception as e:
        logger.error(f"✗ Error transferring to SharePoint: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "SHAREPOINT_ERROR",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500


@bp.route('/list', methods=['POST'])
@require_auth
def list_folder():
    """
    List files in a SharePoint folder.
    
    Request Body:
    {
        "folder_url": "/sites/team/Shared Documents/Reports/"
    }
    
    Returns:
        200 OK with list of files
    """
    try:
        data = request.get_json()
        
        if 'folder_url' not in data:
            return jsonify({
                "error": {
                    "code": "INVALID_PARAMETERS",
                    "message": "Missing required field: folder_url",
                    "timestamp": datetime.utcnow().isoformat() + "Z"
                }
            }), 400
        
        result = list_files(data['folder_url'])
        return jsonify(result), 200
        
    except RuntimeError as e:
        logger.error(f"✗ SharePoint runtime error: {e}")
        return jsonify({
            "error": {
                "code": "SHAREPOINT_NOT_CONFIGURED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 503
    except Exception as e:
        logger.error(f"✗ Error listing SharePoint files: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "SHAREPOINT_ERROR",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500


@bp.route('/download', methods=['POST'])
@require_auth
def download():
    """
    Download a file from SharePoint.
    
    Request Body:
    {
        "file_url": "/sites/team/Shared Documents/report.xlsx",
        "local_path": "/data/downloads/report.xlsx"
    }
    
    Returns:
        200 OK with download details
    """
    try:
        data = request.get_json()
        
        if 'file_url' not in data or 'local_path' not in data:
            return jsonify({
                "error": {
                    "code": "INVALID_PARAMETERS",
                    "message": "Missing required fields: file_url, local_path",
                    "timestamp": datetime.utcnow().isoformat() + "Z"
                }
            }), 400
        
        result = download_file(data['file_url'], data['local_path'])
        return jsonify(result), 200
        
    except RuntimeError as e:
        logger.error(f"✗ SharePoint runtime error: {e}")
        return jsonify({
            "error": {
                "code": "SHAREPOINT_NOT_CONFIGURED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 503
    except Exception as e:
        logger.error(f"✗ Error downloading from SharePoint: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "SHAREPOINT_ERROR",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500


@bp.route('/status', methods=['GET'])
@require_auth
def status():
    """
    Get SharePoint configuration status.
    
    Returns:
        200 OK with SharePoint configuration info
    """
    from services.sharepoint_client import get_sharepoint_info
    return jsonify(get_sharepoint_info()), 200
