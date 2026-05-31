import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect, String, Line

def create_report():
    pdf_filename = "../Quantitative_Risk_Dashboard_Report.pdf"
    
    # Setup document with a clean layout
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Corporate Obsidian & Teal Palette
    PRIMARY = colors.HexColor('#0F172A')      # Slate 900
    SECONDARY = colors.HexColor('#0D9488')    # Teal 600
    TEXT_COLOR = colors.HexColor('#334155')   # Slate 700
    LIGHT_BG = colors.HexColor('#F8FAFC')     # Slate 50
    BORDER_COLOR = colors.HexColor('#E2E8F0')   # Slate 200
    
    # Typography / Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=PRIMARY,
        spaceAfter=8
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=15,
        textColor=SECONDARY,
        spaceAfter=20
    )
    
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=PRIMARY,
        spaceBefore=10,
        spaceAfter=8,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'Body',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=TEXT_COLOR,
        spaceAfter=6
    )
    
    bold_body_style = ParagraphStyle(
        'BoldBody',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    caption_style = ParagraphStyle(
        'Caption',
        parent=body_style,
        fontName='Helvetica-Oblique',
        fontSize=8.5,
        leading=11,
        textColor=SECONDARY,
        alignment=1,
        spaceBefore=4,
        spaceAfter=10
    )
    
    story = []
    
    # Image Dimensions
    IMG_W = 450
    IMG_H = 240
    
    # --- PAGE 1: TITLE & OBJECTIVE & SECURE GATEWAY ---
    story.append(Paragraph("APEX RISK TERMINAL", title_style))
    story.append(Paragraph("Quantitative Risk Intelligence & Analytics Platform Report", subtitle_style))
    story.append(Spacer(1, 5))
    
    # Executive info block
    info_data = [
        [Paragraph("<b>Project Title:</b>", body_style), Paragraph("Apex Risk Terminal (Quantitative Risk Dashboard)", body_style)],
        [Paragraph("<b>Infrastructure Status:</b>", body_style), Paragraph("Local Standalone & Production Ready (Postgres / Redis)", body_style)],
        [Paragraph("<b>Mathematical Models:</b>", body_style), Paragraph("Lo (2002) Sharpe t-Test, GBM Monte Carlo, Historical & Parametric VaR / ES", body_style)],
        [Paragraph("<b>Compiled On:</b>", body_style), Paragraph("May 2026", body_style)]
    ]
    info_table = Table(info_data, colWidths=[130, 370])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_BG),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, BORDER_COLOR),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("Objective", h1_style))
    story.append(Paragraph(
        "The objective of the **Apex Risk Terminal** is to establish an institutional-grade, high-fidelity quantitative risk analytics engine "
        "and real-time portfolio management platform. The application provides modern financial institutions, analysts, and portfolio managers "
        "with deep insights into portfolio risk profile metrics, stress-testing shock projections, and strategy performance measurements. "
        "It visualizes complex data dynamics through a sleek obsidian interface, backed by dynamic database failovers to guarantee "
        "100% operational uptime.",
        body_style
    ))
    
    # Secure Login Screen Screenshot
    story.append(Spacer(1, 5))
    if os.path.exists("screenshot_login.png"):
        story.append(Image("screenshot_login.png", width=IMG_W, height=IMG_H))
        story.append(Paragraph("Figure 1: Apex Risk Terminal secure authentication command center gate.", caption_style))
        
    story.append(PageBreak())
    
    # --- PAGE 2: TERMINAL HOME & CORE METRICS ---
    story.append(Paragraph("Key Platform Features - Terminal Home", h1_style))
    story.append(Paragraph(
        "The Terminal Home serves as the central command hub, delivering high-performance, real-time risk summaries: "
        "<br/>• <b>Real-time NAV Monitoring:</b> Active tracking of Total Assets Under Management ($AUM$) with dynamic P&L flash indicators."
        "<br/>• <b>Value at Risk (95% VaR):</b> Establishes active, continuous risk boundaries to trigger alerting limits."
        "<br/>• <b>Expected Shortfall (ES):</b> Provides tail conditional expectation measurements, modeling average losses beyond VaR limits."
        "<br/>• <b>Performance Timeseries:</b> Beautiful rolling yield curves tracking composite portfolios against volatile cryptocurrency models.",
        body_style
    ))
    
    if os.path.exists("screenshot_home.png"):
        story.append(Image("screenshot_home.png", width=IMG_W, height=IMG_H))
        story.append(Paragraph("Figure 2: Active Terminal Home panel showing real-time cumulative performance and KPI asset aggregates.", caption_style))
        
    story.append(PageBreak())
    
    # --- PAGE 3: STRATEGY COMPARISON & STATISTICAL T-TEST ---
    story.append(Paragraph("Strategy Comparison Panel", h1_style))
    story.append(Paragraph(
        "The comparison engine allows quantitative analysts to upload and run comparison metrics across multiple portfolios: "
        "<br/>• <b>Dynamic Uploader:</b> Real-time CSV parser injecting custom return timeseries streams."
        "<br/>• <b>Ratio Matrix:</b> Comprehensive comparative evaluation tracking Sharpe, Sortino, Calmar, Alpha, Beta, CAGR, and volatility metrics."
        "<br/>• <b>Sharpe Significance t-Test:</b> Employs Andrew Lo's (2002) standard errors under Student's t-distributions to classify Sharpe significance levels (Significant [Green], Moderate [Yellow], Weak [Red]) with high statistical confidence.",
        body_style
    ))
    story.append(Spacer(1, 5))
    
    if os.path.exists("screenshot_compare.png"):
        story.append(Image("screenshot_compare.png", width=IMG_W, height=IMG_H))
        story.append(Paragraph("Figure 3: Strategy Compare portal displaying CSV return upload controls and the quantitative comparative matrix.", caption_style))
        
    story.append(PageBreak())
    
    # --- PAGE 4: RISK MATRIX & MATHEMATICAL FORMULAS ---
    story.append(Paragraph("Risk Engine & Mathematical Metrics", h1_style))
    story.append(Paragraph(
        "The core mathematical framework comprises advanced statistical calculations to monitor risk concentrations:",
        body_style
    ))
    
    # Formulas Table
    formulas_data = [
        [Paragraph("<b>Risk Metric</b>", bold_body_style), Paragraph("<b>Mathematical Implementation & Formulas</b>", bold_body_style)],
        [
            Paragraph("Historical VaR", bold_body_style), 
            Paragraph("Calculates the empirical percentile of a 252-day daily return distribution at confidence level &alpha;:<br/><code>VaR = -Percentile(Daily_Returns, 100 * (1 - Alpha))</code>", body_style)
        ],
        [
            Paragraph("Parametric VaR", bold_body_style), 
            Paragraph("Applies standard normal assumptions based on portfolio variance-covariance parameters:<br/><code>VaR = -(Mean + Z_Score * Std_Dev)</code>", body_style)
        ],
        [
            Paragraph("Monte Carlo VaR", bold_body_style), 
            Paragraph("Simulates 10,000 geometric Brownian motion paths to forecast portfolio returns and extract boundary percentiles.", body_style)
        ],
        [
            Paragraph("Expected Shortfall (ES)", bold_body_style), 
            Paragraph("Calculates the average portfolio loss inside the tail boundary beyond the VaR threshold:<br/><code>ES = E[Loss | Loss > VaR]</code>", body_style)
        ]
    ]
    formulas_table = Table(formulas_data, colWidths=[130, 370])
    formulas_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('BACKGROUND', (0,0), (-1,0), LIGHT_BG),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(formulas_table)
    story.append(Spacer(1, 5))
    
    if os.path.exists("screenshot_risk.png"):
        story.append(Image("screenshot_risk.png", width=IMG_W, height=190))
        story.append(Paragraph("Figure 4: Risk engine showing Value at Risk matrices and asset volatility contributions.", caption_style))
        
    story.append(PageBreak())
    
    # --- PAGE 5: DRAWDOWN DECOMPOSITION ---
    story.append(Paragraph("Historical Drawdown Decomposition", h1_style))
    story.append(Paragraph(
        "Drawdown analysis assesses peak-to-trough losses during highly volatile regimes: "
        "<br/>• <b>Underwater Curve:</b> Continuous visual tracking of current drawdown status relative to historical all-time highs."
        "<br/>• <b>Drawdown Decomposition:</b> Dynamic analytical tables segmenting the top worst historical drawdowns by exact start date, trough point, full recovery timeline, and duration flags.",
        body_style
    ))
    story.append(Spacer(1, 5))
    
    if os.path.exists("screenshot_drawdowns.png"):
        story.append(Image("screenshot_drawdowns.png", width=IMG_W, height=IMG_H))
        story.append(Paragraph("Figure 5: Drawdowns panel displaying underwater drawdown area charts and historical decomposition tables.", caption_style))
        
    story.append(PageBreak())
    
    # --- PAGE 6: ARCHITECTURE, CHALLENGES & CONCLUSION ---
    story.append(Paragraph("System Architecture & Data Flow", h1_style))
    
    # Programmatically Draw Architecture Diagram using ReportLab Shapes
    d = Drawing(500, 75)
    # Background Box
    d.add(Rect(0, 0, 500, 75, fillColor=LIGHT_BG, strokeColor=BORDER_COLOR, strokeWidth=1, rx=5, ry=5))
    
    # Render system components
    nodes = [
        ("React UI (Vite)", 12, 18, 95, 36),
        ("ALB / Nginx Proxy", 127, 18, 105, 36),
        ("FastAPI Core Engine", 252, 18, 110, 36),
        ("RDS (Pg) / Cache (Redis)", 382, 18, 108, 36)
    ]
    
    for label, x, y, w, h in nodes:
        d.add(Rect(x, y, w, h, fillColor=PRIMARY, strokeColor=SECONDARY, strokeWidth=1.2, rx=3, ry=3))
        d.add(String(x + w/2, y + h/2 - 3, label, textAnchor='middle', fillColor=colors.white, fontName='Helvetica-Bold', fontSize=8))
        
    # Flow connect arrows
    arrows = [(107, 36, 127, 36), (232, 36, 252, 36), (362, 36, 382, 36)]
    for x1, y1, x2, y2 in arrows:
        d.add(Line(x1, y1, x2, y2, strokeColor=SECONDARY, strokeWidth=1.5))
        d.add(Line(x2 - 4, y2 - 3, x2, y2, strokeColor=SECONDARY, strokeWidth=1.5))
        d.add(Line(x2 - 4, y2 + 3, x2, y2, strokeColor=SECONDARY, strokeWidth=1.5))
        
    story.append(d)
    story.append(Spacer(1, 8))
    
    # Challenges Section
    story.append(Paragraph("Technical Challenges Faced & Solutions", h1_style))
    
    challenges_data = [
        [Paragraph("<b>1. Standalone Dynamic DB Fallback:</b> Prevented startup crashes when running locally outside Docker. Implemented dynamic SQLAlchemy error interceptors to dynamically build and seed an SQLite database (`risk_dashboard.db`).", body_style)],
        [Paragraph("<b>2. Passlib and Bcrypt 4.x Deprecations:</b> Addressed compatibility crashes where `bcrypt` threw ValueErrors for inputs > 72 bytes. Resolved by pinning `bcrypt==3.2.2` in requirements.", body_style)],
        [Paragraph("<b>3. SQLAlchemy 2.0 String Execution:</b> Patched SQLite statements that crashed under strict SQLAlchemy 2.0 execute rules. Wrapped raw SQL queries inside pre-compiled `text()` elements.", body_style)]
    ]
    ch_table = Table(challenges_data, colWidths=[500])
    ch_table.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(ch_table)
    story.append(Spacer(1, 5))
    
    story.append(Paragraph("Conclusion", h1_style))
    story.append(Paragraph(
        "The **Apex Risk Terminal** demonstrates the potential for enterprise risk systems to be both visually stunning and mathematically rigorous. "
        "By pairing scientific statistical metrics (such as Sharpe t-significance checks and geometric Brownian motion forecasts) with visual analytics "
        "(physics correlation networks, nested class treemaps, and drawdown decomposition arrays), the platform stands ready for "
        "seamless integration into modern institutional workflows and continuous production cloud environments.",
        body_style
    ))
    
    # Build the document
    print("Building PDF...")
    doc.build(story)
    print(f"PDF Successfully Generated: {pdf_filename}")

if __name__ == "__main__":
    create_report()
