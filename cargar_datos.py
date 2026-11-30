import pandas as pd
from sqlalchemy import create_engine

# 1. Conexión a tu base de datos local 'supermarket'
engine = create_engine(
    'mysql+pymysql://root:TU _CONTRASEÑA@localhost:3306/supermarket'
)

print('Leyendo el archivo CSV de forma optimizada...')
ruta_archivo = r'C:\Users\diazr\PycharmProjects\PROYECTO EDER\supermarket_data.csv'

# Leemos por bloques (chunks) de 50,000 filas para que la compu no sufra
chunk_size = 50000
for i, chunk in enumerate(
    pd.read_csv(ruta_archivo, encoding='ISO-8859-1', chunksize=chunk_size)
):
  # Limpiar nombres de columnas en cada bloque
  chunk.columns = chunk.columns.str.strip().str.replace(' ', '_')

  # Si es el primer bloque, reemplaza la tabla; si no, añade los datos (append)
  modo_escritura = 'replace' if i == 0 else 'append'

  chunk.to_sql(
      'ventas',
      con=engine,
      if_exists=modo_escritura,
      index=False,
      method='multi',
  )
  print(f'Bloque {i + 1} cargado exitosamente...')

print('¡Listo! Todos los registros masivos se subieron a MySQL sin congelarse.')