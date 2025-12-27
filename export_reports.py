"""
Export review analysis to various formats: CSV, Excel, PDF, HTML, JSON
"""

import csv
import json
import os
from datetime import datetime
from typing import Dict, List


def export_to_csv(analysis: dict, improvements: list, all_reviews: list, output_file: str):
    """Export analysis to CSV format."""
    # Create CSV files for different data
    base_name = output_file.replace('.csv', '')
    
    # 1. Negative Reviews CSV
    negative_reviews = [r for r in all_reviews if r.get('rating') and r.get('rating') <= 3]
    reviews_file = f"{base_name}_reviews.csv"
    
    with open(reviews_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Rating', 'Review Text', 'Title', 'Reviewer', 'Date', 'Version', 'Review ID'])
        
        for review in negative_reviews:
            writer.writerow([
                review.get('rating', ''),
                review.get('review_text', ''),
                review.get('title', ''),
                review.get('reviewer_name', ''),
                review.get('review_date', ''),
                review.get('app_version', ''),
                review.get('review_id', '')
            ])
    
    # 2. Issue Categories CSV
    categories_file = f"{base_name}_issues.csv"
    with open(categories_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Category', 'Count'])
        
        issue_categories = analysis.get('issue_categories', {})
        category_names = {
            'bugs_crashes': 'Bugs & Crashes',
            'performance': 'Performance Issues',
            'usability': 'Usability Problems',
            'features': 'Missing Features',
            'content_quality': 'Content Quality',
            'pricing': 'Pricing Concerns',
            'customer_service': 'Customer Service',
            'other': 'Other Issues'
        }
        
        for category, count in sorted(issue_categories.items(), key=lambda x: x[1], reverse=True):
            if count > 0:
                writer.writerow([category_names.get(category, category), count])
    
    # 3. Improvements CSV
    improvements_file = f"{base_name}_improvements.csv"
    with open(improvements_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Priority', 'Category', 'Issue', 'Suggestions'])
        
        for improvement in improvements:
            suggestions = ' | '.join(improvement.get('suggestions', []))
            writer.writerow([
                improvement.get('priority', ''),
                improvement.get('category', ''),
                improvement.get('issue', ''),
                suggestions
            ])
    
    print(f"✓ Exported to CSV files:")
    print(f"  • {reviews_file}")
    print(f"  • {categories_file}")
    print(f"  • {improvements_file}")


def export_to_excel(analysis: dict, improvements: list, all_reviews: list, output_file: str):
    """Export analysis to Excel format."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        print("❌ openpyxl not installed. Install with: pip install openpyxl")
        print("   Falling back to CSV export...")
        export_to_csv(analysis, improvements, all_reviews, output_file.replace('.xlsx', '.csv'))
        return
    
    wb = Workbook()
    
    # Remove default sheet
    wb.remove(wb.active)
    
    # Sheet 1: Summary
    ws_summary = wb.create_sheet("Summary")
    ws_summary.append(['Negative Reviews Analysis Summary'])
    ws_summary.append([])
    
    ws_summary.append(['Total Negative Reviews', analysis.get('total_negative_reviews', 0)])
    rating_breakdown = analysis.get('rating_breakdown', {})
    ws_summary.append(['1 Star Reviews', rating_breakdown.get('1_star', 0)])
    ws_summary.append(['2 Star Reviews', rating_breakdown.get('2_star', 0)])
    ws_summary.append(['3 Star Reviews', rating_breakdown.get('3_star', 0)])
    ws_summary.append([])
    
    # Issue Categories
    ws_summary.append(['Issue Categories'])
    issue_categories = analysis.get('issue_categories', {})
    category_names = {
        'bugs_crashes': 'Bugs & Crashes',
        'performance': 'Performance Issues',
        'usability': 'Usability Problems',
        'features': 'Missing Features',
        'content_quality': 'Content Quality',
        'pricing': 'Pricing Concerns',
        'customer_service': 'Customer Service',
        'other': 'Other Issues'
    }
    
    for category, count in sorted(issue_categories.items(), key=lambda x: x[1], reverse=True):
        if count > 0:
            ws_summary.append([category_names.get(category, category), count])
    
    # Sheet 2: Reviews
    ws_reviews = wb.create_sheet("Reviews")
    ws_reviews.append(['Rating', 'Review Text', 'Title', 'Reviewer', 'Date', 'Version', 'Review ID'])
    
    # Style header
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for cell in ws_reviews[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
    
    negative_reviews = [r for r in all_reviews if r.get('rating') and r.get('rating') <= 3]
    for review in negative_reviews:
        ws_reviews.append([
            review.get('rating', ''),
            review.get('review_text', ''),
            review.get('title', ''),
            review.get('reviewer_name', ''),
            review.get('review_date', ''),
            review.get('app_version', ''),
            review.get('review_id', '')
        ])
    
    # Auto-adjust column widths
    for column in ws_reviews.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 100)
        ws_reviews.column_dimensions[column_letter].width = adjusted_width
    
    # Sheet 3: Improvements
    ws_improvements = wb.create_sheet("Improvements")
    ws_improvements.append(['Priority', 'Category', 'Issue', 'Suggestion'])
    
    # Style header
    for cell in ws_improvements[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
    
    for improvement in improvements:
        for suggestion in improvement.get('suggestions', []):
            ws_improvements.append([
                improvement.get('priority', ''),
                improvement.get('category', ''),
                improvement.get('issue', ''),
                suggestion
            ])
    
    wb.save(output_file)
    print(f"✓ Exported to Excel: {output_file}")


def export_to_html(analysis: dict, improvements: list, all_reviews: list, output_file: str):
    """Export analysis to HTML format."""
    negative_reviews = [r for r in all_reviews if r.get('rating') and r.get('rating') <= 3]
    
    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Negative Reviews Analysis</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #366092;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #366092;
            margin-top: 30px;
        }}
        .summary {{
            background: white;
            padding: 20px;
            border-radius: 5px;
            margin: 20px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .review {{
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-left: 4px solid #e74c3c;
            border-radius: 3px;
        }}
        .rating {{
            font-weight: bold;
            color: #e74c3c;
        }}
        .improvement {{
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-radius: 3px;
        }}
        .high-priority {{
            border-left: 4px solid #e74c3c;
        }}
        .medium-priority {{
            border-left: 4px solid #f39c12;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background: white;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{
            background-color: #366092;
            color: white;
        }}
        .meta {{
            color: #666;
            font-size: 0.9em;
            margin-top: 10px;
        }}
    </style>
</head>
<body>
    <h1>Negative Reviews Analysis Report</h1>
    <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    
    <div class="summary">
        <h2>Summary</h2>
        <p><strong>Total Negative Reviews:</strong> {analysis.get('total_negative_reviews', 0)}</p>
        <p><strong>Rating Breakdown:</strong></p>
        <ul>
            <li>1 Star: {analysis.get('rating_breakdown', {}).get('1_star', 0)}</li>
            <li>2 Star: {analysis.get('rating_breakdown', {}).get('2_star', 0)}</li>
            <li>3 Star: {analysis.get('rating_breakdown', {}).get('3_star', 0)}</li>
        </ul>
    </div>
    
    <h2>Issue Categories</h2>
    <table>
        <tr>
            <th>Category</th>
            <th>Count</th>
        </tr>
"""
    
    issue_categories = analysis.get('issue_categories', {})
    category_names = {
        'bugs_crashes': 'Bugs & Crashes',
        'performance': 'Performance Issues',
        'usability': 'Usability Problems',
        'features': 'Missing Features',
        'content_quality': 'Content Quality',
        'pricing': 'Pricing Concerns',
        'customer_service': 'Customer Service',
        'other': 'Other Issues'
    }
    
    for category, count in sorted(issue_categories.items(), key=lambda x: x[1], reverse=True):
        if count > 0:
            html_content += f"        <tr><td>{category_names.get(category, category)}</td><td>{count}</td></tr>\n"
    
    html_content += """    </table>
    
    <h2>Improvement Suggestions</h2>
"""
    
    for improvement in improvements:
        priority_class = 'high-priority' if improvement['priority'] == 'HIGH' else 'medium-priority'
        html_content += f"""    <div class="improvement {priority_class}">
        <h3>{improvement['priority']} PRIORITY: {improvement['category']}</h3>
        <p><strong>Issue:</strong> {improvement['issue']}</p>
        <p><strong>Suggested Actions:</strong></p>
        <ul>
"""
        for suggestion in improvement.get('suggestions', []):
            html_content += f"            <li>{suggestion}</li>\n"
        html_content += """        </ul>
    </div>
"""
    
    html_content += """    <h2>All Negative Reviews</h2>
"""
    
    for review in negative_reviews:
        html_content += f"""    <div class="review">
        <span class="rating">[{review.get('rating', '')} stars]</span>
        <p>{review.get('review_text', '').replace(chr(10), '<br>')}</p>
        <div class="meta">
"""
        if review.get('title'):
            html_content += f"            <strong>Title:</strong> {review.get('title')}<br>\n"
        if review.get('reviewer_name'):
            html_content += f"            <strong>Reviewer:</strong> {review.get('reviewer_name')}<br>\n"
        if review.get('review_date'):
            html_content += f"            <strong>Date:</strong> {review.get('review_date')}<br>\n"
        if review.get('app_version'):
            html_content += f"            <strong>Version:</strong> {review.get('app_version')}<br>\n"
        
        html_content += """        </div>
    </div>
"""
    
    html_content += """</body>
</html>"""
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"✓ Exported to HTML: {output_file}")
    print(f"  Open in your browser to view the report")


def export_to_pdf(analysis: dict, improvements: list, all_reviews: list, output_file: str):
    """Export analysis to PDF format."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT, TA_CENTER
    except ImportError:
        print("❌ reportlab not installed. Install with: pip install reportlab")
        print("   Falling back to HTML export...")
        export_to_html(analysis, improvements, all_reviews, output_file.replace('.pdf', '.html'))
        return
    
    doc = SimpleDocTemplate(output_file, pagesize=letter)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#366092'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    story.append(Paragraph("Negative Reviews Analysis Report", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Summary
    story.append(Paragraph("Summary", styles['Heading2']))
    story.append(Paragraph(f"<b>Total Negative Reviews:</b> {analysis.get('total_negative_reviews', 0)}", styles['Normal']))
    
    rating_breakdown = analysis.get('rating_breakdown', {})
    story.append(Paragraph(f"1 Star: {rating_breakdown.get('1_star', 0)} | 2 Star: {rating_breakdown.get('2_star', 0)} | 3 Star: {rating_breakdown.get('3_star', 0)}", styles['Normal']))
    story.append(Spacer(1, 0.3*inch))
    
    # Issue Categories Table
    story.append(Paragraph("Issue Categories", styles['Heading2']))
    issue_categories = analysis.get('issue_categories', {})
    category_names = {
        'bugs_crashes': 'Bugs & Crashes',
        'performance': 'Performance Issues',
        'usability': 'Usability Problems',
        'features': 'Missing Features',
        'content_quality': 'Content Quality',
        'pricing': 'Pricing Concerns',
        'customer_service': 'Customer Service',
        'other': 'Other Issues'
    }
    
    table_data = [['Category', 'Count']]
    for category, count in sorted(issue_categories.items(), key=lambda x: x[1], reverse=True):
        if count > 0:
            table_data.append([category_names.get(category, category), str(count)])
    
    table = Table(table_data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(table)
    story.append(Spacer(1, 0.3*inch))
    
    # Improvements
    story.append(Paragraph("Improvement Suggestions", styles['Heading2']))
    for improvement in improvements:
        priority_color = colors.HexColor('#e74c3c') if improvement['priority'] == 'HIGH' else colors.HexColor('#f39c12')
        story.append(Paragraph(f"<b><font color='{priority_color.hex()}'>[{improvement['priority']} PRIORITY]</font> {improvement['category']}</b>", styles['Heading3']))
        story.append(Paragraph(f"<b>Issue:</b> {improvement['issue']}", styles['Normal']))
        story.append(Paragraph("<b>Suggestions:</b>", styles['Normal']))
        for suggestion in improvement.get('suggestions', []):
            story.append(Paragraph(f"• {suggestion}", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
    
    # Reviews (first 20 to keep PDF manageable)
    story.append(Paragraph("Sample Negative Reviews", styles['Heading2']))
    negative_reviews = [r for r in all_reviews if r.get('rating') and r.get('rating') <= 3]
    
    for review in negative_reviews[:20]:
        story.append(Paragraph(f"<b>[{review.get('rating', '')} stars]</b>", styles['Normal']))
        review_text = review.get('review_text', '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        story.append(Paragraph(review_text, styles['Normal']))
        story.append(Spacer(1, 0.1*inch))
    
    doc.build(story)
    print(f"✓ Exported to PDF: {output_file}")


def export_to_json(analysis: dict, improvements: list, all_reviews: list, output_file: str):
    """Export analysis to JSON format."""
    negative_reviews = [r for r in all_reviews if r.get('rating') and r.get('rating') <= 3]
    
    export_data = {
        'generated_at': datetime.now().isoformat(),
        'summary': {
            'total_negative_reviews': analysis.get('total_negative_reviews', 0),
            'rating_breakdown': analysis.get('rating_breakdown', {})
        },
        'issue_categories': analysis.get('issue_categories', {}),
        'improvements': improvements,
        'reviews': negative_reviews
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"✓ Exported to JSON: {output_file}")


def export_report(analysis: dict, improvements: list, all_reviews: list, format_type: str = 'all', app_id: str = ''):
    """
    Export analysis report in specified format(s).
    
    Args:
        analysis: Analysis dictionary
        improvements: List of improvement suggestions
        all_reviews: All reviews list
        format_type: 'csv', 'excel', 'html', 'pdf', 'json', or 'all'
        app_id: App ID for filename
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_filename = f"review_analysis_{app_id}_{timestamp}"
    
    formats = {
        'csv': lambda: export_to_csv(analysis, improvements, all_reviews, f"{base_filename}.csv"),
        'excel': lambda: export_to_excel(analysis, improvements, all_reviews, f"{base_filename}.xlsx"),
        'html': lambda: export_to_html(analysis, improvements, all_reviews, f"{base_filename}.html"),
        'pdf': lambda: export_to_pdf(analysis, improvements, all_reviews, f"{base_filename}.pdf"),
        'json': lambda: export_to_json(analysis, improvements, all_reviews, f"{base_filename}.json")
    }
    
    if format_type == 'all':
        print("\n📄 Exporting reports in all formats...")
        for fmt_name, fmt_func in formats.items():
            try:
                fmt_func()
            except Exception as e:
                print(f"  ⚠️  Failed to export {fmt_name}: {e}")
    elif format_type in formats:
        formats[format_type]()
    else:
        print(f"❌ Unknown format: {format_type}")
        print(f"Available formats: {', '.join(formats.keys())}, all")

