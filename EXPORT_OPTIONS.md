# Export Options for Review Analysis

The review analysis can be exported to multiple formats. **Full review text is preserved** in all exports (no truncation).

## Available Formats

### 1. **CSV** (Recommended for Excel)
- **No dependencies** - Works out of the box
- Creates 3 separate CSV files:
  - `*_reviews.csv` - All negative reviews with full text
  - `*_issues.csv` - Issue categories summary
  - `*_improvements.csv` - Improvement suggestions
- **Best for**: Importing into Excel, Google Sheets, or data analysis tools
- **Full text**: ✅ Yes, complete reviews

### 2. **Excel** (.xlsx)
- **Requires**: `pip install openpyxl`
- Single file with multiple sheets:
  - Summary sheet with statistics
  - Reviews sheet with all negative reviews (full text)
  - Improvements sheet with suggestions
- **Best for**: Professional reports, formatted spreadsheets
- **Full text**: ✅ Yes, complete reviews
- **Features**: Auto-sized columns, formatted headers

### 3. **HTML**
- **No dependencies** - Works out of the box
- Beautiful web page with:
  - Summary statistics
  - Issue categories table
  - Improvement suggestions with color coding
  - All negative reviews with full text
- **Best for**: Sharing with team, viewing in browser, printing
- **Full text**: ✅ Yes, complete reviews
- **Features**: Styled, printable, easy to read

### 4. **PDF**
- **Requires**: `pip install reportlab`
- Professional report document with:
  - Summary
  - Issue categories table
  - Improvement suggestions
  - Sample reviews (first 20 to keep file size manageable)
- **Best for**: Official reports, presentations, documentation
- **Full text**: ✅ Yes (first 20 reviews shown, all data in other formats)

### 5. **JSON**
- **No dependencies** - Works out of the box
- Raw data format with:
  - Complete analysis data
  - All improvement suggestions
  - All negative reviews with full text
- **Best for**: Programmatic access, data processing, APIs
- **Full text**: ✅ Yes, complete reviews

## Usage

After running the analysis, you'll be prompted to export:

```
Would you like to export this analysis?
  • CSV - Spreadsheet format (no dependencies)
  • Excel - Formatted spreadsheet (requires openpyxl)
  • HTML - Web page format (no dependencies)
  • PDF - Professional report (requires reportlab)
  • JSON - Raw data format (no dependencies)
  • all - Export in all formats
  • no - Skip export

Enter format (csv/excel/html/pdf/json/all/no):
```

## Installing Optional Dependencies

For Excel export:
```bash
pip install openpyxl
```

For PDF export:
```bash
pip install reportlab
```

## Notes

- **Terminal truncation**: Reviews are only truncated in the terminal display for readability. All export formats contain the **complete, untruncated review text**.
- **File naming**: Files are named with timestamp: `review_analysis_{app_id}_{timestamp}.{ext}`
- **CSV files**: Multiple files are created (one per data type) for easier organization
- **Excel/HTML/PDF**: Single file with all data organized in sheets/sections

