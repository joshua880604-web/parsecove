"""Public BOM-checker links open separately from an in-progress tool session."""
import html

BOM_FILE_URL='/guides/utf8-bom/#bom-file-checker'

def bom_file_link(label='Check the original file for a BOM'):
    return '<a class="inline-link" href="'+BOM_FILE_URL+'" target="_blank" rel="noopener">'+html.escape(label)+'<span class="sr-only"> (opens in a new tab)</span></a>'
