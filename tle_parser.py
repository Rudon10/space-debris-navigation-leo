from sgp4.api import Satrec, WGS72
from sgp4.api import jday
from datetime import datetime
import math

def parse_tle_file(filepath="gp.txt"):
    """
    קורא קובץ TLE ומחזיר רשימה של אובייקטי לוויין.
    """
    satellites = []
    
    try:
        with open(filepath, 'r') as f:
            lines = f.readlines()
            
        # כל לוויין ב-TLE תופס 3 שורות: שם, שורה 1, שורה 2
        for i in range(0, len(lines), 3):
            # מוודא שיש לנו מספיק שורות ושאלו לא שורות ריקות
            if i + 2 < len(lines) and lines[i].strip() and lines[i+1].startswith('1 ') and lines[i+2].startswith('2 '):
                name = lines[i].strip()
                line1 = lines[i+1].strip()
                line2 = lines[i+2].strip()
                
                # יצירת אובייקט לווין בעזרת הספרייה
                satellite = Satrec.twoline2rv(line1, line2)
                
                satellites.append({
                    "name": name,
                    "satellite_object": satellite
                })
                
        return {"status": "success", "satellites": satellites}
        
    except FileNotFoundError:
        return {"status": "error", "message": f"File {filepath} not found."}
    except Exception as e:
         return {"status": "error", "message": f"An error occurred: {e}"}

# בדיקה עצמית
if __name__ == "__main__":
    result = parse_tle_file()
    if result["status"] == "success":
        print(f"Successfully loaded {len(result['satellites'])} satellites from TLE file.")
        if len(result['satellites']) > 0:
            print(f"First satellite: {result['satellites'][0]['name']}")
    else:
        print(f"Error: {result['message']}")


def get_satellite_positions(satellites_list, target_time: datetime):
    """
    מקבלת רשימת לוויינים וזמן, ומחשבת את מיקום ה-X,Y,Z והמהירות של כל לוויין.
    אלו יהיו 'נקודות המכשול' שלנו עבור הגיאומטריה המרחבית.
    """
    jd, fr = jday(target_time.year, target_time.month, target_time.day, 
                  target_time.hour, target_time.minute, target_time.second)
    
    positions = []
    for sat_data in satellites_list:
        satellite = sat_data["satellite_object"]
        # r = וקטור מיקום (x,y,z), v = וקטור מהירות
        e, r, v = satellite.sgp4(jd, fr) 
        
        if e == 0: # אם החישוב המתמטי עבר בהצלחה
            positions.append({
                "name": sat_data["name"],
                "position_km": r, 
                "velocity_km_s": v
            })
            
    return positions