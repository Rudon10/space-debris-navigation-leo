import math

# קבועים אסטרופיזיקליים
EARTH_RADIUS_KM = 6371.0
MU_EARTH = 398600.4418 # פרמטר הכבידה הסטנדרטי של כדור הארץ (km^3/s^2)

def calculate_disposal_burn(current_altitude_km: float, target_perigee_km: float = 400.0) -> dict:
    """
    מחשב את שינוי המהירות הנדרש (Delta-V) כדי להסיט זבל ממסלול מעגלי
    למסלול אליפטי שנושק לאטמוספירה (מסלול השמדה).
    """
    if current_altitude_km <= target_perigee_km:
        return {"status": "error", "message": "Debris is already in a decaying orbit."}
        
    # רדיוסים ממרכז כדור הארץ
    r_current = EARTH_RADIUS_KM + current_altitude_km
    r_target_perigee = EARTH_RADIUS_KM + target_perigee_km
    
    # 1. מהירות הזבל במסלול המעגלי הנוכחי (לפני הדחיפה)
    # לפי המשוואה: v = sqrt(GM / r)
    velocity_initial = math.sqrt(MU_EARTH / r_current)
    
    # 2. חישוב המסלול האליפטי החדש
    # הציר החצי-גדול (Semi-major axis) של האליפסה החדשה
    a_new = (r_current + r_target_perigee) / 2.0
    
    # 3. המהירות הנדרשת בנקודה הנוכחית כדי להיכנס לאליפסה (משוואת Vis-viva)
    velocity_transfer = math.sqrt(MU_EARTH * (2.0 / r_current - 1.0 / a_new))
    
    # 4. כמות הדלק/דחף הנדרשת (ההפרש בין המהירויות)
    delta_v = velocity_initial - velocity_transfer
    
    return {
        "status": "success",
        "current_velocity_km_s": velocity_initial,
        "new_velocity_km_s": velocity_transfer,
        "delta_v_required_km_s": delta_v, # שינוי המהירות הדרוש
        "new_apogee_km": current_altitude_km,
        "new_perigee_km": target_perigee_km
    }

# קוד קטן לבדיקה עצמית (ירוץ רק אם נריץ את הקובץ הזה ספציפית)
if __name__ == "__main__":
    # נבדוק כמה דחף צריך כדי להוריד זבל מגובה 800 ק"מ לגובה 400 ק"מ
    result = calculate_disposal_burn(800.0, 400.0)
    print("--- Physics Engine Test ---")
    for key, value in result.items():
        print(f"{key}: {value}")