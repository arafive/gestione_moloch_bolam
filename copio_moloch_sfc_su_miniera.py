"""Copio MOLOCH_sfc da /mnt/ARC_STORICO su /project/meteo/DanieleC/Modelli_Meteo/MOLOCH_sfc."""

import os

import pandas as pd

range_date = pd.date_range('2020-01-01 00:00:00', '2023-12-31 00:00:00', freq='1D')

for d in range_date:
    anno   = d.year
    mese   = f'{d.month:02d}'
    giorno = f'{d.day:02d}'
    
    comando = f'ssh dcarnevale@linuxge.ge.infn.it mkdir -p /project/meteo/DanieleC/Modelli_Meteo/MOLOCH_sfc/{anno}/{mese}/{giorno}'
    print(comando)
    os.system(comando)
    
    file_da_copiare = [f'molita15sfc_{anno}{mese}{giorno}00.grib2', f'molita15sfc_{anno}{mese}{giorno}00.idx', f'molita15sfc_{anno}{mese}{giorno}00.ctl']
    for f in file_da_copiare:
        comando = f'rsync -ahvvuP --stats /mnt/ARC_STORICO/BOLAM/{anno}/{mese}/{giorno}/{f} dcarnevale@linuxge.ge.infn.it:/project/meteo/DanieleC/Modelli_Meteo/MOLOCH_sfc/{anno}/{mese}/{giorno}'
        print(comando)
        os.system(comando)
    
print('\n\nDone')
