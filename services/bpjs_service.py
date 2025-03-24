import requests
import json
from datetime import datetime
from config import APP_CONFIG

class BPJSService:
    def __init__(self):
        self.base_url = "https://apijkn.bpjs-kesehatan.go.id/vclaim-rest-1.1"
        self.cons_id = APP_CONFIG.get('BPJS_CONS_ID', '')
        self.secret_key = APP_CONFIG.get('BPJS_SECRET_KEY', '')
        self.user_key = APP_CONFIG.get('BPJS_USER_KEY', '')

    def _get_timestamp(self):
        return datetime.now().strftime('%Y%m%d%H%M%S')

    def _get_signature(self):
        timestamp = self._get_timestamp()
        signature = f"{self.cons_id}&{timestamp}"
        # In production, implement proper signature generation
        return signature, timestamp

    def _get_headers(self):
        signature, timestamp = self._get_signature()
        return {
            'X-cons-id': self.cons_id,
            'X-timestamp': timestamp,
            'X-signature': signature,
            'user_key': self.user_key,
            'Content-Type': 'application/json'
        }

    def check_bpjs_status(self, bpjs_number):
        """Check BPJS card status"""
        try:
            url = f"{self.base_url}/Peserta/nokartu/{bpjs_number}/tglSEP/{datetime.now().strftime('%Y-%m-%d')}"
            response = requests.get(url, headers=self._get_headers())
            return response.json()
        except Exception as e:
            return {'error': str(e)}

    def create_sep(self, data):
        """Create SEP (Surat Eligibilitas Peserta)"""
        try:
            url = f"{self.base_url}/SEP/2.0/insert"
            response = requests.post(url, headers=self._get_headers(), json=data)
            return response.json()
        except Exception as e:
            return {'error': str(e)}

    def get_sep(self, no_sep):
        """Get SEP details"""
        try:
            url = f"{self.base_url}/SEP/{no_sep}"
            response = requests.get(url, headers=self._get_headers())
            return response.json()
        except Exception as e:
            return {'error': str(e)}

    def update_sep(self, no_sep, data):
        """Update SEP"""
        try:
            url = f"{self.base_url}/SEP/2.0/update"
            data['noSEP'] = no_sep
            response = requests.put(url, headers=self._get_headers(), json=data)
            return response.json()
        except Exception as e:
            return {'error': str(e)}

    def delete_sep(self, no_sep):
        """Delete SEP"""
        try:
            url = f"{self.base_url}/SEP/{no_sep}/delete"
            response = requests.delete(url, headers=self._get_headers())
            return response.json()
        except Exception as e:
            return {'error': str(e)} 