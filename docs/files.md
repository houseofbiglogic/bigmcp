# Reading files

The assistant can read the text of files stored in Odoo: PDF, Word (`.docx`), Excel (`.xlsx`),
PowerPoint (`.pptx`), OpenDocument, CSV, XML and plain text. You can ask, for example, "What is the
delivery date in the contract attached to order S00042?". Long files are read in parts.

It cannot read **scanned documents and images**, nor the old `.doc` and `.xls` formats. When only
some pages of a PDF are scanned, the assistant is told their page numbers so that it does not take
the document as fully read.
