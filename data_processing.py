"""
Processamento de dados para dashboard de ondas de calor.
Versão completa com métodos para análise de ondas de calor.
"""
import pandas as pd
import numpy as np
from datetime import datetime, date
import os
import logging
from typing import List, Optional
from cache_manager import cache_manager
from config_paths import DATA_DIR, PROCESSED_DIR
from functools import lru_cache

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def cached_dataframe(key_prefix: str = ""):
    """Decorator para cachear resultados de funções que retornam DataFrames."""
    def decorator(func):
        @lru_cache(maxsize=32)
        def wrapper(*args, **kwargs):
            import hashlib
            key_str = str(args) + str(sorted(kwargs.items()))
            cache_key = hashlib.md5(key_str.encode()).hexdigest()
            full_key = f"{key_prefix}_{cache_key}" if key_prefix else cache_key
            cached = cache_manager.get(full_key)
            if cached is not None:
                return cached
            result = func(*args, **kwargs)
            if isinstance(result, pd.DataFrame):
                cache_manager.set(full_key, result)
            return result
        return wrapper
    return decorator

class DataProcessor:
    def __init__(self, file_path: Optional[str] = None):
        parquet_path = os.path.join(PROCESSED_DIR, "temp.parquet")
        excel_path = file_path or os.path.join(DATA_DIR, "temp.xlsx")
        
        if os.path.exists(parquet_path):
            self.file_path = parquet_path
            self.use_parquet = True
            logger.info(f"Usando arquivo Parquet: {self.file_path}")
        else:
            self.file_path = excel_path
            self.use_parquet = False
            logger.info(f"Usando arquivo Excel: {self.file_path}")
        
        self.df = None
        self.cidades = []
        self.anos = []
        self.load_data()

    def load_data(self) -> pd.DataFrame:
        """Carrega os dados do arquivo Parquet (prioritário) ou Excel."""
        try:
            logger.info(f"Tentando carregar dados do arquivo: {self.file_path}")
            
            if not os.path.exists(self.file_path):
                logger.warning(f"Arquivo não encontrado: {self.file_path}")
                filename = os.path.basename(self.file_path)
                alt_path = os.path.join(DATA_DIR, filename)
                if os.path.exists(alt_path):
                    logger.info(f"Arquivo encontrado em DATA_DIR: {alt_path}")
                    self.file_path = alt_path
                else:
                    logger.error(f"Arquivo não encontrado. Verifique se {filename} está em {DATA_DIR}")
                    return pd.DataFrame()
            
            cache_key = f"hw_data_{os.path.getmtime(self.file_path) if os.path.exists(self.file_path) else 0}"
            cached_df = cache_manager.get(cache_key)
            if cached_df is not None:
                logger.info("Dados carregados do cache")
                df = cached_df.copy()
            else:
                df = None
            
            if df is None:
                logger.info("Arquivo encontrado, iniciando leitura...")
                if self.use_parquet:
                    df = pd.read_parquet(self.file_path, engine='pyarrow')
                else:
                    df = pd.read_excel(self.file_path, engine='openpyxl')
                logger.info(f"Dados lidos com sucesso. Shape: {df.shape}")
            
            # Processa dados
            logger.info("Processando dados...")
            if "index" in df.columns:
                if not pd.api.types.is_datetime64_any_dtype(df["index"]):
                    df["index"] = pd.to_datetime(df["index"], errors="coerce")
                if "year" not in df.columns or df["year"].isna().any():
                    df["year"] = df["index"].dt.year
                if "month" not in df.columns or df["month"].isna().any():
                    df["month"] = df["index"].dt.month
                logger.info("Colunas 'year' e 'month' criadas/atualizadas")
            
            # Normaliza isHW
            if "isHW" in df.columns:
                if df["isHW"].dtype == 'bool':
                    df["isHW"] = df["isHW"].map({True: "TRUE", False: "FALSE"}).astype(str)
                elif df["isHW"].dtype in ['int64', 'int32', 'float64', 'float32']:
                    df["isHW"] = df["isHW"].map({1: "TRUE", 1.0: "TRUE", 0: "FALSE", 0.0: "FALSE"}).fillna("FALSE").astype(str)
                else:
                    df["isHW"] = df["isHW"].astype(str).str.upper().str.strip()
                    df["isHW"] = df["isHW"].replace(["", "nan", "NAN", "NONE", "NULL"], "FALSE")
            
            if "cidade" in df.columns:
                if df["cidade"].dtype == 'category':
                    df["cidade"] = df["cidade"].astype(str)
                df["cidade"] = df["cidade"].astype(str).str.strip()
                df = df[df["cidade"].notna() & (df["cidade"] != "nan")]
            
            if "year" in df.columns:
                if df["year"].dtype == 'category':
                    df["year"] = df["year"].astype(str).astype(int)
                elif not pd.api.types.is_integer_dtype(df["year"]):
                    df["year"] = pd.to_numeric(df["year"], errors='coerce').astype('Int64')
                df = df[df["year"].notna()]
                df = df[df["year"] <= 2023]
            
            self.df = df
            if "cidade" in df.columns:
                self.cidades = sorted(df["cidade"].unique().tolist())
            else:
                self.cidades = []
            if "year" in df.columns:
                self.anos = sorted([int(x) for x in df["year"].unique().tolist() if pd.notna(x)])
            else:
                self.anos = []
            
            cache_manager.set(cache_key, df)
            logger.info(f"Dados processados. Cidades: {len(self.cidades)}, Anos: {len(self.anos)}")
            return df
                
        except Exception as e:
            logger.error(f"Erro ao carregar dados: {str(e)}")
            logger.exception("Detalhes do erro:")
            return pd.DataFrame()

    def _normalize_isHW(self, series: pd.Series) -> pd.Series:
        """Normaliza a coluna isHW para garantir comparações corretas."""
        if series.dtype == 'bool':
            return series.map({True: "TRUE", False: "FALSE"}).astype(str)
        elif series.dtype in ['int64', 'int32', 'float64', 'float32']:
            return series.map({1: "TRUE", 1.0: "TRUE", 0: "FALSE", 0.0: "FALSE"}).fillna("FALSE").astype(str)
        else:
            normalized = series.astype(str).str.upper().str.strip()
            normalized = normalized.replace(["", "nan", "NAN", "NONE", "NULL"], "FALSE")
            return normalized

    @cached_dataframe(key_prefix="hw_monthly")
    def calculate_hw_monthly(self, cidade: str, ano: int) -> pd.DataFrame:
        """Calcula a frequência mensal de ondas de calor para um ano específico."""
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        
        dff = self.df[(self.df["cidade"] == cidade) & (self.df["year"] == ano)].copy()
        dff["index"] = pd.to_datetime(dff["index"])
        
        all_months = pd.date_range(start=f"{ano}-01-01", end=f"{ano}-12-31", freq="M")
        all_months_df = pd.DataFrame({
            "mes": all_months.strftime("%B"),
            "month": all_months.month
        })
        
        if "isHW" in dff.columns:
            isHW_normalized = self._normalize_isHW(dff["isHW"])
            hw_mask = isHW_normalized == "TRUE"
        else:
            hw_mask = pd.Series([False] * len(dff), index=dff.index)
        
        monthly_counts = dff[hw_mask].groupby(dff["index"].dt.month).size().reset_index(name="frequencia")
        monthly_counts.columns = ["month", "frequencia"]
        
        monthly_counts = all_months_df.merge(monthly_counts, on="month", how="left").fillna({"frequencia": 0})
        monthly_counts = monthly_counts.sort_values("month")
        
        return monthly_counts[["mes", "frequencia"]]

    @cached_dataframe(key_prefix="hw_monthly_all")
    def calculate_hw_monthly_all_years(self, cidade: str) -> pd.DataFrame:
        """Calcula a frequência mensal de ondas de calor para todos os anos."""
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        
        dff = self.df[self.df["cidade"] == cidade].copy()
        dff["index"] = pd.to_datetime(dff["index"])
        
        all_months = pd.DataFrame({
            "mes": ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"],
            "month": range(1, 13)
        })
        
        if "isHW" in dff.columns:
            isHW_normalized = self._normalize_isHW(dff["isHW"])
            hw_mask = isHW_normalized == "TRUE"
        else:
            hw_mask = pd.Series([False] * len(dff), index=dff.index)
        
        monthly_counts = dff[hw_mask].groupby(dff["index"].dt.month).size().reset_index(name="frequencia")
        monthly_counts.columns = ["month", "frequencia"]
        
        monthly_counts = all_months.merge(monthly_counts, on="month", how="left").fillna({"frequencia": 0})
        monthly_counts = monthly_counts.sort_values("month")
        
        return monthly_counts[["mes", "frequencia"]]

    def get_heat_wave_days(self, cidade: str) -> List[date]:
        """Retorna os dias com ondas de calor (isHW == TRUE) para uma cidade."""
        if self.df is None or self.df.empty:
            return []
        
        if "isHW" in self.df.columns:
            isHW_normalized = self._normalize_isHW(self.df['isHW'])
            hw_mask = isHW_normalized == "TRUE"
            return self.df[(self.df['cidade'] == cidade) & hw_mask]['index'].dt.date.tolist()
        else:
            return []

    @cached_dataframe(key_prefix="heatmap_data")
    def prepare_heatmap_data(self) -> pd.DataFrame:
        """Prepara dados para o heatmap de ondas de calor (dias) por ano e cidade."""
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        
        if "isHW" in self.df.columns:
            isHW_normalized = self._normalize_isHW(self.df["isHW"])
            hw_mask = isHW_normalized == "TRUE"
        else:
            hw_mask = pd.Series([False] * len(self.df), index=self.df.index)
        
        df_heatmap_days = self.df[hw_mask].groupby(["cidade", "year"]).size().reset_index(name="count")
        
        all_combinations = pd.MultiIndex.from_product(
            [self.cidades, list(range(1981, 2024))],
            names=["cidade", "year"]
        ).to_frame(index=False)
        
        df_heatmap_days = all_combinations.merge(df_heatmap_days, on=["cidade", "year"], how="left").fillna({"count": 0})
        
        return df_heatmap_days

    @cached_dataframe(key_prefix="heatmap_events")
    def prepare_heatmap_events_data(self) -> pd.DataFrame:
        """Prepara dados para o heatmap de eventos de ondas de calor por ano e cidade."""
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        
        df_copy = self.df.copy()
        
        if "isHW" in df_copy.columns:
            isHW_normalized = self._normalize_isHW(df_copy['isHW'])
            df_copy['isHW_bool'] = isHW_normalized == "TRUE"
        else:
            df_copy['isHW_bool'] = False
        
        df_copy['group'] = (df_copy['isHW_bool'] != df_copy['isHW_bool'].shift()).cumsum()
        hw_groups = df_copy[df_copy['isHW_bool']].copy()
        hw_periods = hw_groups.groupby(['cidade', 'year', 'group']).size().reset_index(name='duration')
        hw_periods = hw_periods[hw_periods['duration'] >= 3]
        hw_events = hw_periods.groupby(['cidade', 'year'])['group'].nunique().reset_index(name='count')
        
        all_combinations = pd.MultiIndex.from_product(
            [self.cidades, list(range(1981, 2024))],
            names=["cidade", "year"]
        ).to_frame(index=False)
        
        hw_events = all_combinations.merge(hw_events, on=["cidade", "year"], how="left").fillna({"count": 0})
        
        return hw_events
