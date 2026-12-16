import streamlit as st
import pandas as pd
import numpy as np
from io import BytesIO
import traceback
from datetime import datetime

import models.utils as ut


# Import PDF layout libraries
from reportlab.lib.pagesizes import A4, letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
import models.numbered_canvas as nc
from models.utils import TARIFF_CONFIG_R,TARIFF_CONFIG_NR
import models.utils as ut



# --- 3. PDF GENERATION ENGINE ---
def _generate_pdf(dataframe,dfAvailableBalance:pd.DataFrame):
    buffer = BytesIO()
    # Margins setup
    margin_y=12*mm
    margin_x=10*mm
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=margin_x, leftMargin=margin_x, topMargin=margin_y, bottomMargin=margin_y)
    story = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=20, spaceAfter=15, textColor=colors.HexColor("#1A365D"))
    meta_style = ParagraphStyle('MetaStyle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor("#4A5568"))
    section_style=ParagraphStyle("SectionStyle",parent=styles["Heading2"],fontSize=14,spaceBefore=40,spaceAfter=5,textColor=colors.HexColor("#2d3748"))  
    legend_style=ParagraphStyle("LegendStyle",parent=styles["Normal"],fontSize=7.5,spaceBefore=2,spaceAfter=5,textColor=colors.HexColor("#4A5568"))  
    foot_not_style=ParagraphStyle("FootNoteStyle",parent=styles["Heading2"],fontSize=9,spaceBefore=5,spaceAfter=1,textColor=colors.HexColor("#de3e16"))  
   
    now = datetime.now()
    string_date = now.strftime("%Y-%m-%d %H:%M:%S")
    # Document Header
    story.append(Paragraph("⚡Smart-Meter Energy Records & Billing  Report", title_style))
    story.append(Paragraph(f"Generated Rows: {len(dataframe)} rows processed.", meta_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"Report Date: {string_date}", meta_style))
    story.append(Spacer(1, 15))
    header_style=styles["Normal"].clone("TableHeader")
    header_style.fontName="Helvetica-Bold"
    header_style.fontSize=8.5
    header_style.leading=10
    header_style.aligment=1
    header_style.textColor=colors.white
    body_style=styles["Normal"].clone("TableBody")
    body_style.fontName="Helvetica-Bold"
    body_style.fontSize=8
    body_style.leading=10
    body_style.aligment=1
    body_style.textColor=colors.black
        
   
    
    # Setup Table Data & Headers
    table_data = [[Paragraph("Row Index",header_style),Paragraph("Meter Asset No.",header_style)
                   , Paragraph("Data Time",header_style),
                     Paragraph("Daily Consumption (kWh)",header_style),
                      Paragraph('kWh Consumed (Cumulative Current Month)',header_style),
                       Paragraph("kWh Charge[Daily] (Gh¢)",header_style)]]
    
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
    
    reportlab_chart= ut.draw_line_chart(dataframe["Data Time"],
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
    
    av_reportlab_chart= ut.draw_line_chart(dfAvailableBalance["Data Time"],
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

# --- 4. WEB INTERFACE USER INTERFACE (STREAMLIT) ---
with st.container(horizontal=False,key="three_pahse_page",width="stretch"):
    st.set_page_config(page_title="1-pahse or 3-phase", page_icon="⚡", layout="wide")

    st.title("1-phase | 3-pahse Page")
# File Uploader component

    uploaded_file = st.file_uploader("Import Meter Excel Spreadsheet (.xlsx)",key="upload_three_phase", type=["xlsx","xls"],width='stretch', help="Upload the raw meter data export")
    tariff_type = st.selectbox("Select Tariff Type", ["Residential", "Non-Residential"], index=0, help="Select the tariff type for calculations")
   
    
    if uploaded_file is not None:
        try:
            # Load raw file data layer
            df_raw = pd.read_excel(uploaded_file,engine='calamine',sheet_name=0)

            
            # Guard checking framework to verify expected column naming parameters match raw layout
            required_cols = ["Child Data Item", "Data Time", "Meter Asset No.", "Reading Result(secondary side)"]
            if not all(col in df_raw.columns for col in required_cols):
                st.error(f"Error: Spreadsheet format incorrect. Missing columns. File must contain exact headers: {required_cols}")
            else:
                # Filter targeted data rows
                kwh_mask = df_raw["Child Data Item"] == "Active Energy (|+A|+|-A|) Combined Total [Daily]"
                bal_mask = df_raw["Child Data Item"] == "Available Credit [Daily]"
                dp_mask = df_raw["Child Data Item"] == "Recharge amount of current month"
                df_filtered = df_raw[kwh_mask].copy()
                df_Recharge_amount_filtered = df_raw[dp_mask].copy()
                df_availble_balance=df_raw[bal_mask].copy()

                kwh_row_count=df_filtered.shape[0]
                ra_row_count=df_Recharge_amount_filtered.shape[0]
                ab_row_count=df_availble_balance.shape[0]
                           
                if kwh_row_count <=0:
                    st.warning(' 🙈 Your data does not contain "Active Energy (|+A|+|-A|) Combined Total [Daily]" readings')
                    st.stop()
                if ra_row_count <=0:
                    st.warning(' 🙈 Your data does not contain "Recharge amount of current month" readings')
                    st.stop()
                if ab_row_count <=0:
                    st.warning(' 🙈 Your data does not contain "Available Credit [Daily]" readings')
                    st.stop()

                df_Recharge_amount_filtered=df_Recharge_amount_filtered[[
                    "Meter Asset No.",
                    "Child Data Item",
                    "Data Time",
                    "Reading Result(secondary side)",
                ]]
                df_availble_balance=df_availble_balance[[
                    "Meter Asset No.",
                    "Child Data Item",
                    "Data Time",
                    "Reading Result(secondary side)",
                ]]

                
                # Action button
                if st.button("Run Consumption Computation", type="primary"):
                    with st.spinner("Processing tiers..."):
                        
                        # Core Processing Pipeline
                        df_filtered['Data Time'] = pd.to_datetime(df_filtered['Data Time'])

                        df_Recharge_amount_filtered["Reading Result(secondary side)"] = pd.to_numeric(
                            df_Recharge_amount_filtered["Reading Result(secondary side)"]
                        ).astype(dtype=int)

                        df_Recharge_amount_filtered["Data Time"] = pd.to_datetime(df_Recharge_amount_filtered["Data Time"])
                        df_availble_balance["Data Time"] = pd.to_datetime(df_availble_balance["Data Time"])



                        df_filtered = df_filtered.sort_values(by=['Meter Asset No.', 'Data Time']).reset_index(drop=True)
                        df_availble_balance = df_availble_balance.sort_values(by=["Meter Asset No.", "Data Time"] ).reset_index(drop=True)
                        df_Recharge_amount_filtered = df_Recharge_amount_filtered.sort_values( by=["Meter Asset No.", "Data Time"]).reset_index(drop=True)



                        dic_deposit = (df_Recharge_amount_filtered.groupby(["Meter Asset No.", "Data Time"])["Reading Result(secondary side)" ]
                            .first()
                            .to_dict()
                        )
                        prev_balance = df_availble_balance.groupby(
                            by="Meter Asset No.",
                        )[
                            "Reading Result(secondary side)"
                        ].shift(1)
                        cur_balance = df_availble_balance["Reading Result(secondary side)"]

                        raw_spent = (prev_balance - cur_balance).fillna(0)

                        matched_deposit = pd.Series(
                            [
                                dic_deposit.get((m, d), 0.00)
                                for m, d in zip(
                                    df_availble_balance["Meter Asset No."], df_availble_balance["Data Time"]
                                )
                            ],
                            index=df_availble_balance.index,
                        )

                        df_availble_balance["Amount of money spent [Daily] (Gh¢)"] = np.where(
                            raw_spent < 0, raw_spent + matched_deposit, raw_spent
                        )

                        df_availble_balance.rename(columns={"Reading Result(secondary side)":"Available Credit [Daily] (Gh¢)"},inplace=True)

                        df_filtered['Month'] = df_filtered['Data Time'].dt.to_period('M')
                        df_filtered['kWh Consumed (Daily)'] = (
                            df_filtered.groupby(['Meter Asset No.'])['Reading Result(secondary side)'].diff().fillna(0.0)
                        )


                        df_filtered["BillingMonth"]=np.where(df_filtered['Data Time'].dt.day==1,(df_filtered['Data Time']-pd.offsets.BMonthBegin(1)).dt.to_period('M'),(df_filtered['Month']))
                       
                        df_filtered['kWh Consumed (Cumulative Current Month)'] = (
                            df_filtered.groupby(['Meter Asset No.',"BillingMonth"])['kWh Consumed (Daily)'].cumsum()
                        )
                        
                        # Map dynamic pricing array across tracking elements
                        if tariff_type == "Residential":
                            df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_residential, axis=1)
                        elif tariff_type=="Non-Residential":
                            df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_non_residential, axis=1)
                        df_filtered = df_filtered.drop(columns=['Month'])
                        
                        # Display success message and visual summary table inside screen views
                        st.success("Calculations complete!")
                        display_cols_for_available_bal=['Meter Asset No.', 'Data Time',"Available Credit [Daily] (Gh¢)","Amount of money spent [Daily] (Gh¢)"]
                        display_cols = ['Meter Asset No.', 'Data Time', 'kWh Consumed (Daily)', 'kWh Consumed (Cumulative Current Month)', 'kWh Charge (GHS)']
                        st.dataframe(df_filtered[display_cols], use_container_width=True)

                        
                        # Pass calculations context directly into binary PDF compilation engine
                        pdf_data_stream = _generate_pdf(df_filtered[display_cols],df_availble_balance[display_cols_for_available_bal])
                        
                        # Create Native Download Link inside view state windows
                        now = datetime.now()
                        string_date = now.strftime("%Y%m%d%H%M%S")
                        st.download_button(
                            label="📥 Download Generated PDF Report",
                            data=pdf_data_stream,
                             file_name=f"{df_filtered["Meter Asset No."].iloc[0]}_Report_{string_date}.pdf",
                            mime="application/pdf",
                            type="primary"
                        )
                        
        except Exception as error_msg:

            print(f"{error_msg}->:\n{traceback.format_exc()}")
            st.error(f"Processing structural anomaly detected: {error_msg}")
