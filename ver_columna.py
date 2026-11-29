import pandas as pd
from sqlalchemy import create_engine

engine = create_engine(
    "mysql+pymysql://root:TU_CONTRASEÑA@localhost:3306/supermarket"
)
df_prueba = pd.read_sql("SELECT * FROM ventas LIMIT 1", con=engine)
print(df_prueba.columns.tolist())