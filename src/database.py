import os
from pathlib import Path
import pandas as pd
from datetime import datetime, timedelta

DEFAULT_CSV = "records.csv"
COLUMNS = ["datetime", 
           "gender",
           "age", 
           "height",
           "weight", 
           "BMI",
           "body_fat", 
           "visceral_fat", 
           "bone_mass", 
           "muscle_mass", 
           "bmr", 
           "metabolic_age",
           "intake_calories"]

class Database:
    def __init__(self, csv_path=DEFAULT_CSV):
        self.csv_path = Path(csv_path)
        if not self.csv_path.exists():
            self._initialize_csv()

    def _initialize_csv(self):
        df = pd.DataFrame(columns=COLUMNS)
        df.to_csv(self.csv_path, index=False)

    def add_record(self, record: dict):
        df = pd.read_csv(self.csv_path)
        new_record = {col: record.get(col, "") for col in COLUMNS}
        new_df = pd.DataFrame([new_record])
        df = pd.concat([df, new_df], ignore_index=True)
        df.to_csv(self.csv_path, index=False)

    def get_all_records(self):
        df = pd.read_csv(self.csv_path)
        return df.to_dict(orient="records")
    
    def get_records_by_date_range(self, start_date=None, end_date=None, days_back=None):
        """
        根據日期範圍獲取記錄
        Args:
            start_date: 開始日期 (YYYY-MM-DD 格式)
            end_date: 結束日期 (YYYY-MM-DD 格式)
            days_back: 從今天往前幾天 (會覆蓋 start_date 和 end_date)
        """
        df = pd.read_csv(self.csv_path)
        
        if df.empty:
            return df
        
        # 確保 datetime 欄位是 datetime 格式
        df['datetime'] = pd.to_datetime(df['datetime'])
        
        if days_back is not None:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
        elif start_date is not None and end_date is not None:
            start_date = pd.to_datetime(start_date).date()
            end_date = pd.to_datetime(end_date).date()
        else:
            return df  # 沒有指定範圍，返回所有記錄
        
        # 篩選日期範圍
        mask = (df['datetime'].dt.date >= start_date) & (df['datetime'].dt.date <= end_date)
        filtered_df = df.loc[mask]
        
        return filtered_df.sort_values('datetime')
    
    def get_records_with_columns(self, columns=None, start_date=None, end_date=None, days_back=None):
        """
        根據指定欄位和日期範圍獲取記錄
        Args:
            columns: 要返回的欄位列表，如果為 None 則返回所有欄位
            其他參數同 get_records_by_date_range
        """
        df = self.get_records_by_date_range(start_date, end_date, days_back)
        
        if df.empty:
            return df
        
        if columns is not None:
            # 確保 datetime 欄位總是包含在內，方便繪圖
            if 'datetime' not in columns:
                columns = ['datetime'] + columns
            # 只選擇存在的欄位
            available_columns = [col for col in columns if col in df.columns]
            df = df[available_columns]
        
        return df
