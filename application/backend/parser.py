import io,sys,json,zipfile
from src.features import skills

def extract(raw):
    stream=io.BytesIO(raw)
    if raw.startswith(b'%PDF-'):
        from pypdf import PdfReader
        pdf=PdfReader(stream)
        if pdf.is_encrypted or len(pdf.pages)>20: raise ValueError()
        text='\n'.join(p.extract_text() or '' for p in pdf.pages)
    elif raw.startswith(b'PK'):
        from docx import Document
        with zipfile.ZipFile(stream) as archive:
            files=archive.infolist()
            if len(files)>300 or sum(f.file_size for f in files)>16000000 or 'word/document.xml' not in archive.namelist(): raise ValueError()
        stream.seek(0)
        doc=Document(stream)
        text='\n'.join([p.text for p in doc.paragraphs]+[c.text for t in doc.tables for row in t.rows for c in row.cells])
    else: raise ValueError()
    if not text.strip(): raise ValueError()
    return skills(text)
if __name__=='__main__':
    print(json.dumps(extract(sys.stdin.buffer.read())))
