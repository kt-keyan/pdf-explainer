from fpdf import FPDF

pdf = FPDF()
pdf.add_page()
pdf.set_font("Arial", size=12)
pdf.cell(200, 10, txt="RAG System Validation Document", ln=1, align="C")
pdf.cell(200, 10, txt="This is a test document to verify the PDF ingestion pipeline.", ln=2, align="L")
pdf.cell(200, 10, txt="The secret code is 'ALPHA-TANGO-77'. If you can retrieve this, the RAG is working.", ln=3, align="L")
pdf.cell(200, 10, txt="LangChain is often heavy, but a pure implementation is robust.", ln=4, align="L")
pdf.output("test_document.pdf")
print("PDF generated.")
