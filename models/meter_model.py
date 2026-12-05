import pandas as pd
from enum import Enum
class MeterModel:
   def __init__(self) -> None:
      pass

   def get_phaseType(self,dataFrame:pd.DataFrame)->phaseType:
    meterNumber=str(dataFrame["Meter Asset No."].iloc[0])
    phase=phaseType.SINGLE_PHASE
   
    if len(meterNumber)==11:
        meter =meterNumber[2:3]
        if meter=="1":
            phase =phaseType.SINGLE_PHASE
        elif meter=="2":
            phase = phaseType.THREE_PHASE
        elif meter=="3":
             phase=phaseType.LV_CT
        elif meter=="4":
             phase= phaseType.HV_CT





    return phase


class phaseType(Enum):
   SINGLE_PHASE=1
   THREE_PHASE=2
   LV_CT=3
   HV_CT=4
