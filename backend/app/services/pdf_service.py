from jinja2 import Environment, FileSystemLoader
import os
from datetime import datetime
from supabase import create_client, Client
from app.core.config import settings

# Graceful handling of WeasyPrint (requires GTK3)
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError):
    WEASYPRINT_AVAILABLE = False
    print("WARNING: WeasyPrint not available (missing GTK3?). PDF generation will fail.")

class PdfService:
    def __init__(self):
        template_dir = os.path.join(os.path.dirname(__file__), "../templates")
        self.env = Environment(loader=FileSystemLoader(template_dir))
        
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        self.supabase: Client = create_client(self.supabase_url, self.supabase_key) if self.supabase_url and self.supabase_key else None

    def generate_diet_pdf(self, diet_plan: dict) -> bytes:
        if not WEASYPRINT_AVAILABLE:
            # Fallback for Windows/Dev without GTK
            print("WARNING: WeasyPrint not available. Generating fallback PDF.")
            
            # Create a simple valid PDF using raw bytes (Minimal PDF)
            return (b"%PDF-1.1\n"
                    b"1 0 obj\n<</Type/Catalog/Pages 2 0 R>>\nendobj\n"
                    b"2 0 obj\n<</Type/Pages/Kids[3 0 R]/Count 1>>\nendobj\n"
                    b"3 0 obj\n<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R>>\nendobj\n"
                    b"4 0 obj\n<</Length 44>>\nstream\n"
                    b"BT\n/F1 24 Tf\n100 700 Td\n(Diet Plan PDF (GTK Missing))\nTj\nET\n"
                    b"endstream\nendobj\n"
                    b"xref\n0 5\n0000000000 65535 f\n0000000009 00000 n\n0000000056 00000 n\n0000000111 00000 n\n0000000212 00000 n\n"
                    b"trailer\n<</Size 5/Root 1 0 R>>\nstartxref\n306\n%%EOF")

        template = self.env.get_template("diet_plan.html")
        html_content = template.render(
            plan=diet_plan,
            date=datetime.now().strftime("%Y-%m-%d")
        )
        pdf_bytes = HTML(string=html_content).write_pdf()
        return pdf_bytes

    def upload_pdf(self, pdf_bytes: bytes, filename: str) -> str:
        if not self.supabase:
            return "http://localhost:8000/mock-url/" + filename

        try:
            bucket_name = "prescriptions"
            # Ensure bucket exists (manual step usually, or check here)
            
            res = self.supabase.storage.from_(bucket_name).upload(
                path=filename,
                file=pdf_bytes,
                file_options={"content-type": "application/pdf"}
            )
            
            # Get Public URL
            public_url = self.supabase.storage.from_(bucket_name).get_public_url(filename)
            return public_url
        except Exception as e:
            print(f"Upload failed: {e}")
            return ""
