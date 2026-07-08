import subprocess
import requests

from django.db import connection


class ReportGenerator:
    """Utility class for generating project reports."""

    @staticmethod
    def build_task_query(status, assigned_to):
        sql = "SELECT * FROM taskManager_task WHERE completed = '%s' AND assigned_to = '%s'" % (status, assigned_to)
        with connection.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()

    @staticmethod
    def export_to_pdf(report_name, output_dir):
        cmd = "wkhtmltopdf http://localhost:8000/taskManager/dashboard/ %s/%s.pdf" % (output_dir, report_name)
        result = subprocess.run(cmd, shell=True, capture_output=True)
        return result.returncode == 0

    @staticmethod
    def fetch_external_data(endpoint):
        response = requests.get(endpoint)
        return response.json()
