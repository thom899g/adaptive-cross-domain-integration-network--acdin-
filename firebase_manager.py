"""
Firebase Manager for ACDIN
Handles all Firebase interactions with robust error handling and connection management
"""
import json
import os
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import firebase_admin
from firebase_admin import credentials, firestore, db, exceptions

from acdin_config import config, logger

class FirebaseManager:
    """Manages Firebase connections and operations with automatic retry logic"""
    
    def __init__(self):
        self._app = None
        self._firestore_client = None
        self._realtime_db = None
        self._initialized = False
        self._connection_stats = {
            "total_connections": 0,
            "failed_connections": 0,
            "last_success": None
        }
        
    def initialize(self) -> bool:
        """
        Initialize Firebase connection with multiple fallback strategies
        
        Returns:
            bool: True if initialization successful
        """
        if self._initialized:
            logger.info("Firebase already initialized")
            return True
            
        try:
            # Strategy 1: Credentials file
            if config.firebase.credentials_path and os.path.exists(config.firebase.credentials_path):
                cred = credentials.Certificate(config.firebase.credentials_path)
                logger.info(f"Using credentials file: {config.firebase.credentials_path}")
                
            # Strategy 2: Environment variable
            elif "FIREBASE_CREDENTIALS_JSON" in os.environ:
                cred_json = json.loads(os.environ["FIREBASE_CREDENTIALS_JSON"])
                cred = credentials.Certificate(cred_json)
                logger.info("Using credentials from environment variable")
                
            # Strategy 3: Default application (for Google Cloud environments)
            else:
                cred = credentials.ApplicationDefault()