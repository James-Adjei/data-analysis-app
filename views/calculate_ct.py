
import traceback
import streamlit as st
import pandas as pd
import numpy as np

from datetime import datetime
from models.meter_model import MeterModel,phaseType

from models.utils import TARIFF_CONFIG_R,TARIFF_CONFIG_HV,TARIFF_CONFIG_LV,TARIFF_CONFIG_MV,TARIFF_CONFIG_NR
import models.utils as ut




# --- 3. PDF GENERATION ENGINE ---



CT_RATIO=["_","100_5","200_5","300_5","400_5","500_5","800_5","1200_5","2000_5"]
CT_RATIO_DIC={"_":1,"100_5":20,"200_5":50,"300_5":60,"400_5":80,"500_5":100,"800_5":160,"1200_5":240,"2000_5":400}
PT_RATIO=["_","11.5kV_110V","34.5kV_110V","11.5kV_115V","34.5kV_115V"]
PT_RATIO_DIC={"_":1,"11.5kV_110V":104.55,"34.5kV_110V":313.64,"34.5kV_115V":300,"11.5kV_115V":100}
TARIFF_TYPE=["_","Residential", "Non-Residential","SLT-LV","SLT-MV","SLT-HV"]

with st.container(horizontal=False,key="ct_page",width="stretch"):
    st.set_page_config(page_title="CT Computation", page_icon="⚡", layout="wide")


    st.title("CT | CTPT Page")
  
    uploaded_file = st.file_uploader("Import Meter Excel Spreadsheet (.xlsx)", type=["xlsx","xls"],width='stretch', help="Upload the raw meter data export",key="upload_ct")
    tariff_type = st.selectbox("Select Tariff Type",TARIFF_TYPE , index=0, help="Select the tariff type for calculations")
     
    col1,col2 = st.columns([1,1])
    ct_r = col1.selectbox("Select CT ratio", CT_RATIO, index=0, help="Select the CT Ratio for calculations")
    pt_r = col2.selectbox("Select PT ratio", PT_RATIO, index=0, help="Select the PT Ratio for calculations")
    total_multiplier:float =float(CT_RATIO_DIC[ct_r] * PT_RATIO_DIC[pt_r])
    col2.text(f"Total multiplier:{round(total_multiplier,4)}",text_alignment="right")
if uploaded_file is not None:
    try:
        # Load raw file data layer
        df_raw = pd.read_excel(uploaded_file,engine='calamine',sheet_name=0)
        required_cols = ["Child Data Item", "Data Time", "Meter Asset No.", "Reading Result(secondary side)"]
        if not all(col in df_raw.columns for col in required_cols):
            st.error(f"Error: Spreadsheet format incorrect. Missing columns. File must contain exact headers: {required_cols}")
        else:
             # Filter targeted data rows
            mask = df_raw["Child Data Item"] == "Active Energy (+) Total [Daily]"
            bal_mask = df_raw["Child Data Item"] == "Available Credit [Daily]"
            dp_mask = df_raw["Child Data Item"] == "Recharge amount of current month"

            df_filtered = df_raw[mask].copy()
            row_count=df_raw[mask].shape[0]
            df_Recharge_amount_filtered = df_raw[dp_mask].copy()
            df_availble_balance=df_raw[bal_mask].copy()

            ra_row_count=df_Recharge_amount_filtered.shape[0]
            ab_row_count=df_availble_balance.shape[0]

           
            if row_count <=0:
                st.warning(' 🙈 Your data does not contain "Active Energy (+) Total [Daily]" readings')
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

            if st.button("Run Consumption Computation", type="primary"):
                mphase=MeterModel().get_phaseType(dataFrame=df_filtered)
               
                if mphase!=phaseType.LV_CT and mphase!=phaseType.HV_CT:
                    st.error("⛔ Running Consumption computation for 1-phase or 3-phase is prohibited on this page.")
                    st.stop()
                elif mphase==phaseType.LV_CT and CT_RATIO_DIC[ct_r]==1:
                    st.warning("⚠️ CT ratio not selected")
                    st.stop()
                elif mphase==phaseType.HV_CT and CT_RATIO_DIC[ct_r]==1:
                    st.warning("⚠️ CT ratio not selected")
                    st.stop()

                elif mphase==phaseType.HV_CT and PT_RATIO_DIC[pt_r]==1:
                    st.warning("⚠️ PT ratio not selected")
                    st.stop()
                elif mphase==phaseType.LV_CT and PT_RATIO_DIC[pt_r]!=1:
                    st.error("⛔ PT ratio is not allowed for LV CTs")
                    st.stop()
                with st.spinner("Processing tiers..."):
                    # Core Processing Pipeline
                    df_filtered['Data Time'] = pd.to_datetime(df_filtered['Data Time'])

                    df_Recharge_amount_filtered["Reading Result(secondary side)"] = pd.to_numeric(
                            df_Recharge_amount_filtered["Reading Result(secondary side)"]
                        ).astype(dtype=int)

                    df_Recharge_amount_filtered["Data Time"] = pd.to_datetime(df_Recharge_amount_filtered["Data Time"])
                    df_availble_balance["Data Time"] = pd.to_datetime(df_availble_balance["Data Time"])

                    # cumputing Total Multiplier
                    df_filtered = df_filtered.sort_values(by=['Meter Asset No.', 'Data Time']).reset_index(drop=True)
                    df_filtered['Primary Reading'] = (
                                                df_filtered.apply(lambda x: (x['Reading Result(secondary side)']*total_multiplier),axis=1)
                                            )
                    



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
                                            df_filtered.groupby('Meter Asset No.')['Primary Reading'].diff().fillna(0.0)
                                        )
                    df_filtered["BillingMonth"]=np.where(df_filtered['Data Time'].dt.day==1,(df_filtered['Data Time']-pd.offsets.BMonthBegin(1)).dt.to_period('M'),(df_filtered['Month']))
                       


                   
                    df_filtered['kWh Consumed (Cumulative Current Month)'] = (
                        df_filtered.groupby(['Meter Asset No.', 'BillingMonth'])['kWh Consumed (Daily)'].cumsum()
                    )

                    
                    if tariff_type == "Residential":
                        df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_residential, axis=1)
                    elif tariff_type== "Non-Residential":
                        df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_non_residential, axis=1)
                    elif tariff_type=="SLT-LV":
                        df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_LV, axis=1)
                    elif tariff_type=="SLT-MV":
                        df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_MV, axis=1)
                    elif tariff_type=="SLT-HV":
                        df_filtered['kWh Charge (GHS)'] = df_filtered.apply(ut.calculate_daily_charge_HV, axis=1)
                    else:
                        st.warning("Tariff type not selected!😒")         

                    if tariff_type!="_":
                        df_filtered = df_filtered.drop(columns=['Month'])
                                            
                        # Display success message and visual summary table inside screen views
                        st.success("Calculations complete!")
                        display_cols_for_available_bal=['Meter Asset No.', 'Data Time',"Available Credit [Daily] (Gh¢)","Amount of money spent [Daily] (Gh¢)"]
                                            
                        display_cols = ['Meter Asset No.', 'Data Time', 'kWh Consumed (Daily)','kWh Consumed (Cumulative Current Month)', 'kWh Charge (GHS)']
                        st.dataframe(df_filtered[display_cols], use_container_width=True)

                    
                        # Pass calculations context directly into binary PDF compilation engine
                        pdf_data_stream = ut.generate_ct_pdf(dataframe= df_filtered[display_cols],dfAvailableBalance= df_availble_balance[display_cols_for_available_bal],ct_r=ct_r,pt_r=pt_r)
                    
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
            



