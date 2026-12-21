"""Bound PDF extraction separately from the main process on Linux."""
import sys
import io
if sys.platform.startswith('linux'):
    import resource
    resource.setrlimit(resource.RLIMIT_AS,(400*1024**2,400*1024**2))
    resource.setrlimit(resource.RLIMIT_CPU,(5,5))
from pypdf import PdfReader

reader=PdfReader(io.BytesIO(sys.stdin.buffer.read(2000001)))
if reader.is_encrypted or len(reader.pages)>50:
    sys.exit(2)
text='\f'.join(p.extract_text() for p in reader.pages)
if not text.strip() or len(text)>120000:
    sys.exit(2)
sys.stdout.buffer.write(text.encode())
