import pandas as pd
from pandas import Timestamp

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as mticker
from datetime import datetime

from numpy.typing import ArrayLike
from typing import Union

from reportlab.platypus import Image
from io import BytesIO

# Import PDF layout libraries
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
import models.numbered_canvas as nc




# --- 1. TARIFF CONFIGURATION ---
TARIFF_CONFIG_R = {
    "tiers": [
        {"max_limit": 30, "rate": 0.9443},         # Tier 1: 0 to 30 kWh
        {"max_limit": 300, "rate": 2.1394},        # Tier 2: >30 to 300 kWh
        {"max_limit": float('inf'), "rate": 2.8268} # Tier 3: 300+ kWh
    ],
    "surcharge_threshold": 30,
    "surcharge_amount": 44.4540,
    "low_user_service_fee": 2.1333
}
TARIFF_CONFIG_NR = { 
    "tiers": [
        {"max_limit": 300, "rate": 2.2219},        # Tier 1: 0 to 300 kWh
        {"max_limit": float('inf'), "rate": 2.7061} # Tier 2: 300+ kWh
    ],
    "service_fee": 14.9138
}
TARIFF_CONFIG_LV={
    "tiers": [
        {"max_limit": 300, "rate": 3.0026},        #
    ],
    "service_fee": 600.00
}
TARIFF_CONFIG_MV={
    "tiers": [
        {"max_limit": 0, "rate": 2.6079},        #
    ],
    "service_fee": 600.00
}
TARIFF_CONFIG_HV={
    "tiers": [
        {"max_limit": 0, "rate": 2.3560},        #
    ],
    "service_fee": 600.00
}


def calculate_daily_charge_residential(row:dict[str,Union[float,str,Timestamp]]): 
    daily_kwh = float(row['kWh Consumed (Daily)'])
    cum_kwh_end = float(row['kWh Consumed (Cumulative Current Month)'])
    cum_kwh_start = cum_kwh_end - daily_kwh

    energy_charge = 0.0
    thresh = TARIFF_CONFIG_R["surcharge_threshold"]
    
    # Safe date execution handling regardless of incoming series type string/timestamp
    timestamp = pd.to_datetime(row['Data Time'])

    # 1. Apply service fee on Day 2 based on entry status to avoid cross-over edge losses
    if timestamp.day == 2 and cum_kwh_start <= thresh:
        energy_charge += TARIFF_CONFIG_R["low_user_service_fee"]

    # 2. Early escape guard for zero/negative consumption entries
    if daily_kwh <= 0:
        return round(energy_charge, 4)
        
    # 3. Progressive Interval Split Loop
    previous_limit = 0.0
    for tier in TARIFF_CONFIG_R["tiers"]:
        limit = tier["max_limit"]
        rate = tier["rate"]
        
        tier_start = max(previous_limit, cum_kwh_start)
        tier_end = min(limit, cum_kwh_end)
        
        if tier_end > tier_start:
            energy_charge += (tier_end - tier_start) * rate
            
        previous_limit = limit

    # 4. Threshold Surcharge Trigger
    if cum_kwh_start <= thresh and cum_kwh_end > thresh:
        energy_charge += TARIFF_CONFIG_R["surcharge_amount"]
       
    return round(energy_charge, 4)

def calculate_daily_charge_non_residential(row:dict[str,Union[float,str,Timestamp]]):
    daily_kwh:float = row['kWh Consumed (Daily)']
    cum_kwh_end:float = row['kWh Consumed (Cumulative Current Month)']
    cum_kwh_start:float = cum_kwh_end - daily_kwh
   

    energy_charge = 0.0000
    previous_limit = 0.0000
    timestamp=pd.to_datetime(row['Data Time'])

    if timestamp.day==2:
        energy_charge+=TARIFF_CONFIG_NR["service_fee"]

    if daily_kwh<=0:
        return round(energy_charge,4)

    for tier in TARIFF_CONFIG_NR["tiers"]:
        limit:float = tier["max_limit"]
        rate:float = tier["rate"]
        
        tier_start:float = max(previous_limit, cum_kwh_start)
        tier_end:float = min(limit, cum_kwh_end)

        if tier_end > tier_start:
            energy_charge+=(tier_end-tier_start)*rate

        previous_limit=limit

    return round(energy_charge, 4)

def calculate_daily_charge_LV(row:dict[str,Union[float,str,Timestamp]]):
    daily_kwh:float = row['kWh Consumed (Daily)']
    cum_kwh_end:float = row['kWh Consumed (Cumulative Current Month)']
    cum_kwh_start:float = cum_kwh_end - daily_kwh
   

    energy_charge = 0.0000
   
    timestamp=pd.to_datetime(row['Data Time'])

    if timestamp.day==2:
        energy_charge+=TARIFF_CONFIG_LV["service_fee"]

    if daily_kwh<=0:
        return round(energy_charge, 4)
    
    tier= TARIFF_CONFIG_LV["tiers"][0]

    energy_charge+= (daily_kwh* tier['rate'])
    return round(energy_charge, 4)

def calculate_daily_charge_MV(row:dict[str,Union[float,str,Timestamp]]):
    daily_kwh:float = row['kWh Consumed (Daily)']
    cum_kwh_end:float = row['kWh Consumed (Cumulative Current Month)']
    cum_kwh_start:float = cum_kwh_end - daily_kwh
    

    energy_charge = 0.0000
    
    timestamp=pd.to_datetime(row['Data Time'])

    if timestamp.day==2:
        energy_charge+=TARIFF_CONFIG_MV["service_fee"]

    if daily_kwh<=0:
        return round(energy_charge, 4)
    
    tier= TARIFF_CONFIG_MV["tiers"][0]

    energy_charge+= (daily_kwh* tier['rate'])

    return round(energy_charge, 4)
    
def calculate_daily_charge_HV(row:dict[str,Union[float,str,Timestamp]]):
    daily_kwh:float = row['kWh Consumed (Daily)']
    cum_kwh_end:float = row['kWh Consumed (Cumulative Current Month)']
    cum_kwh_start:float = cum_kwh_end - daily_kwh
    

    energy_charge = 0.0000
    
    timestamp=pd.to_datetime(row['Data Time'])

    if timestamp.day==2:
        energy_charge+=TARIFF_CONFIG_HV["service_fee"]

    if daily_kwh<=0:
        return round(energy_charge, 4)
    
    tier= TARIFF_CONFIG_HV["tiers"][0]

    energy_charge+= (daily_kwh* tier['rate'])

    return round(energy_charge, 4)



def generate_ct_pdf(dataframe:pd.DataFrame,dfAvailableBalance:pd.DataFrame,ct_r:str,pt_r:str):
    buffer = BytesIO()
    # Margins setup
    margin_y=12*mm
    margin_x=10*mm
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=margin_x, leftMargin=margin_x, topMargin=margin_y, bottomMargin=margin_y)
    story = []
    ctr= ct_r.replace('_',"/") if ct_r!="_" else "5/5"
    ptr=pt_r.replace("_","/") if pt_r!="_" else "1/1"
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=20, spaceAfter=15, textColor=colors.HexColor("#1A365D"))
    meta_style = ParagraphStyle('MetaStyle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor("#4A5568"))
    tr_style = ParagraphStyle('MetaStyle', parent=styles['Normal'], fontSize=12, textColor=colors.HexColor("#10274F"))
    section_style=ParagraphStyle("SectionStyle",parent=styles["Heading2"],fontSize=14,spaceBefore=40,spaceAfter=5,textColor=colors.HexColor("#2d3748"))  
    legend_style=ParagraphStyle("LegendStyle",parent=styles["Normal"],fontSize=7.5,spaceBefore=2,spaceAfter=5,textColor=colors.HexColor("#4A5568"))  
    foot_not_style=ParagraphStyle("FootNoteStyle",parent=styles["Heading2"],fontSize=9,spaceBefore=2,spaceAfter=5,textColor=colors.HexColor("#de3e16"))  
       
    
    
    now = datetime.now()
    string_date = now.strftime("%Y-%m-%d %H:%M:%S")
    # Document Header
    story.append(Paragraph("⚡ Smart-Meter Energy Records & Billing  Report", title_style))
    story.append(Paragraph(f"Generated Rows: {len(dataframe)} rows processed.", meta_style))
    story.append(Paragraph(f"CT Ratio: {ctr} --|||-- PT Ratio: {ptr}",tr_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"Report Date: {string_date}", meta_style))
    story.append(Spacer(1, 15))
    header_style=styles["Normal"].clone("TableHeader")
    header_style.fontName="Helvetica-Bold"
    header_style.fontSize=8.5
    header_style.leading=10
    header_style.alignment=1
    header_style.textColor=colors.white
    body_style=styles["Normal"].clone("TableBody")
    body_style.fontName="Helvetica-Bold"
    body_style.fontSize=8
    body_style.leading=10
    body_style.alignment=1
    body_style.textColor=colors.black
        
   
    
    # Setup Table Data & Headers
    table_data = [[Paragraph("Row Index",header_style),Paragraph("Meter Asset No.",header_style)
                   , Paragraph("Data Time",header_style), 
                     Paragraph("Daily Consumption (kWh)",header_style),
                     Paragraph('kWh Consumed (Cumulative Current Month)',header_style),
                       Paragraph("Daily Charge (GHS)",header_style)]]
    
    # Loop over dataframe to populate layout rows
    for _, row in dataframe.iterrows():
        table_data.append([
            Paragraph(str(row.name),body_style),
           Paragraph( str(row["Meter Asset No."]),body_style),
            Paragraph(row["Data Time"].strftime('%Y-%m-%d'),body_style),
          Paragraph ( f"{row['kWh Consumed (Daily)']:,.2f}",body_style),
          Paragraph(f"{row['kWh Consumed (Cumulative Current Month)']:,.2f}",body_style),
           Paragraph (f"{row['kWh Charge (GHS)']:,.2f}",body_style)
        ])
        
  
    # Set clear explicit widths for standard 8.27" x 11.89" A4 size page
    tbl_tariff_width=[36,86,82,152,86,94]
    tariff_table = Table(table_data, colWidths=tbl_tariff_width,repeatRows=1)
    
    # Apply clean corporate styling properties
    tariff_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('TOPPADDING', (0,0), (-1,0), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
    ]))
    
    story.append(tariff_table)


    story.append(Paragraph("📈 Consumption Trend",section_style))
    


    reportlab_chart= draw_line_chart(dataframe["Data Time"],
           dataframe['kWh Consumed (Daily)'],
           label="Daily Usage",title="Daily Consumption (kWh) trend",
           xlabel="Consumption Date",ylabel="kWh consumed (daily)")

    story.append(reportlab_chart)

    story.append(Paragraph("💵 Actual amount of money deduction extracted from the meter",section_style))
    
    av_bal_data=[[Paragraph('Meter Asset No.',header_style), 
                  Paragraph('Data Time',header_style),
                  Paragraph("Available Credit [Daily] (Gh¢)",header_style)
                  ,Paragraph("Amount of money spent [Daily] (Gh¢)",header_style)]]
    for _,row in dfAvailableBalance.iterrows():
        av_bal_data.append(
           [Paragraph(str(row['Meter Asset No.']),body_style), 
            Paragraph(row['Data Time'].strftime('%Y-%m-%d'),body_style),
            Paragraph(f"{row["Available Credit [Daily] (Gh¢)"]:,.2f}",body_style),
            Paragraph(f"{row["Amount of money spent [Daily] (Gh¢)"]:,.2f}",body_style)]
        )

    tbl_Av_bal_width=[86,82,152,152]
    table_av_bal=Table(av_bal_data,colWidths=tbl_Av_bal_width,repeatRows=1)
    table_av_bal.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,0), 8),
            ('TOPPADDING', (0,0), (-1,0), 8),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
        ]))
    story.append(table_av_bal)

        
    story.append(Paragraph("📈 Daily Expense Trend",section_style))
    
    av_reportlab_chart= draw_line_chart(dfAvailableBalance["Data Time"],
        dfAvailableBalance["Amount of money spent [Daily] (Gh¢)"],
        label="Daily Usage",title="Trend of Daily amount spent on energy",
        xlabel="Consumption Date",ylabel="amount spent (daily)")

    story.append(av_reportlab_chart)



    varience_data=[[
        Paragraph('Row Index',header_style), 
        Paragraph('Meter Asset No.',header_style), 
                    Paragraph('Data Time',header_style),
                    Paragraph("Amount of money spent [Daily] (Gh¢)",header_style)
                    ,Paragraph("kWh Charge[Daily] (GHS)",header_style),
                    Paragraph("Variance (Gh¢)",header_style)
                    ]]
    varience_df=pd.merge(dataframe,dfAvailableBalance,on=["Meter Asset No.","Data Time"],how="inner")
    varience_df["kWh Charge[Daily] (GHS)"]=dataframe.loc[:, "kWh Charge (GHS)"]
    varience_df["Amount of money spent [Daily] (Gh¢)"]=dfAvailableBalance.loc[:, "Amount of money spent [Daily] (Gh¢)"]

    varience_df["Variance (Gh¢)"]=varience_df["Amount of money spent [Daily] (Gh¢)"]-varience_df["kWh Charge[Daily] (GHS)"]
    for _,row in varience_df.iterrows():    
        varience_data.append(
            [Paragraph(str(row.name),body_style), 
            Paragraph(str(row['Meter Asset No.']),body_style), 
            Paragraph(row['Data Time'].strftime('%Y-%m-%d'),body_style),
            Paragraph(f"{row["Amount of money spent [Daily] (Gh¢)"]:,.2f}",body_style),
            Paragraph(f"{row["kWh Charge[Daily] (GHS)"]:,.2f}",body_style),
            Paragraph(f"{row["Variance (Gh¢)"]:,.2f}",body_style)
            ]
        )
    tbl_varience_width=[36,86,82,152,86,94]
    table_varience=Table(varience_data,colWidths=tbl_varience_width,repeatRows=1)
    table_varience.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,0), 8),
            ('TOPPADDING', (0,0), (-1,0), 8),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
        ]))

    story.append(Paragraph("💰 Variance between actual deduction and computed charge",section_style))
    story.append(table_varience)






    story.append(Paragraph("Please, note that this report is for illustrative purposes only.",foot_not_style))


    doc.build(story, canvasmaker=nc.NumberedCanvas)
    buffer.seek(0)
    return buffer



def draw_line_chart( *args: Union[float, ArrayLike, str],label="Daily Usage",title:str,xlabel:str,ylabel:str):
    plt.figure(figsize=(7.2,3.2))
        
    plt.plot(
       *args,
        color="#3182ce",
        linewidth=2,
        marker="o",
        markersize=4,
        label=label

    )
    
    plt.title(title,fontdict={
        "fontsize":10,
        "fontweight":'bold',
        "color":"#2d3748"
    },pad=10
    )
    plt.xlabel(xlabel=xlabel,fontdict={
        "fontsize":8,
        "color":"#4a5568"
    })
    plt.ylabel(ylabel=ylabel,fontdict={
        "fontsize":8,
        "color":"#4a5568"
    })
    plt.gca().yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    plt.gca().yaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    plt.gca().xaxis.set_major_locator(mdates.DayLocator(interval=1))
    plt.gcf().autofmt_xdate()

    plt.grid(True,linestyle='--',which='major',alpha=0.5,color="#75a9ee")
    plt.tick_params(axis="both",which="major",labelsize=8,colors="#4a5568")

    for spine in ['top','right']:
        plt.gca().spines[spine].set_visible(False)
    
    plt.tight_layout()
    chart_buffer=BytesIO()
    plt.savefig(chart_buffer,format="png",dpi=200)
    chart_buffer.seek(0)

    reportlab_chart= Image(chart_buffer,width=520,height=230)
    return reportlab_chart