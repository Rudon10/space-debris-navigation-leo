from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import math
import navigation_engine

# ייבוא המנועים שיצרנו
import tle_parser
import physics_engine

app = FastAPI(title="Space Debris ADR Geometry Server")

# טעינת המכשולים (הלוויינים הפעילים) לזיכרון כשהשרת עולה
print("Loading TLE data...")
tle_data = tle_parser.parse_tle_file("gp.txt")
if tle_data["status"] == "success":
    active_satellites_db = tle_data["satellites"]
    print(f"Loaded {len(active_satellites_db)} satellites successfully.")
else:
    active_satellites_db = []
    print("Warning: Could not load TLE data. Check if gp.txt exists.")

# --- מודלים של נתונים ---

class Vector3(BaseModel):
    x: float
    y: float
    z: float

class SpaceObject(BaseModel):
    id: str
    position: Vector3
    mass: float

class Debris(SpaceObject):
    current_altitude_km: float

class SimulationRequest(BaseModel):
    collector: SpaceObject
    target_debris: Debris
    target_perigee_km: float = 400.0
    # זמן הסימולציה הנוכחי כדי לדעת איפה המכשולים
    simulation_time: datetime = datetime.utcnow()

# --- לוגיקה גיאומטרית: מניעת התנגשויות ---

def check_segment_sphere_collision(p1: Vector3, p2: Vector3, sphere_center: dict, radius: float = 10.0) -> bool:
    """
    גיאומטריה במרחב: בודק אם קטע הישר (מסלול הלוויין בין p1 ל-p2)
    חותך כדור (מכשול חוסם ברדיוס 10 ק"מ).
    """
    # חישוב וקטור הכיוון של המסלול
    dx = p2.x - p1.x
    dy = p2.y - p1.y
    dz = p2.z - p1.z
    
    # חישוב וקטור מהתחלת המסלול למרכז המכשול
    cx = sphere_center['position_km'][0] - p1.x
    cy = sphere_center['position_km'][1] - p1.y
    cz = sphere_center['position_km'][2] - p1.z
    
    segment_length_squared = dx*dx + dy*dy + dz*dz
    if segment_length_squared == 0:
        return False # p1 ו-p2 הן אותה נקודה
        
    # מציאת הנקודה הקרובה ביותר על הישר למרכז הכדור (היטל וקטורי)
    t = (cx*dx + cy*dy + cz*dz) / segment_length_squared
    
    # אם t חורג מ-[0,1], הנקודה הקרובה ביותר נמצאת מחוץ לקטע שלנו
    t = max(0.0, min(1.0, t))
    
    # מציאת הקואורדינטות של הנקודה הקרובה ביותר
    closest_x = p1.x + t * dx
    closest_y = p1.y + t * dy
    closest_z = p1.z + t * dz
    
    # מרחק בריבוע בין מרכז הכדור לנקודה הקרובה ביותר
    dist_squared = (closest_x - sphere_center['position_km'][0])**2 + \
                   (closest_y - sphere_center['position_km'][1])**2 + \
                   (closest_z - sphere_center['position_km'][2])**2
                   
    return dist_squared <= (radius * radius)

# --- נתיב ה-API ---

@app.post("/calculate_mission")
def calculate_mission(request: SimulationRequest):
    # 1. חישוב פיזיקלי של צריכת האנרגיה להורדת הזבל
    burn_plan = physics_engine.calculate_disposal_burn(
        current_altitude_km=request.target_debris.current_altitude_km,
        target_perigee_km=request.target_perigee_km
    )
    
    if burn_plan["status"] == "error":
        raise HTTPException(status_code=400, detail=burn_plan["message"])
        
    # 2. חישוב מיקומי כל המכשולים ברגע המבוקש
    obstacles_positions = tle_parser.get_satellite_positions(
        active_satellites_db[:500], # ניקח רק 500 כרגע כדי לא להעמיס על החישוב
        request.simulation_time
    )
    
    # 3. ניווט גיאומטרי: חילוץ קואורדינטות והפעלת וורונוי
    obstacle_coords = [obs["position_km"] for obs in obstacles_positions]
    
    start_pos = [request.collector.position.x, request.collector.position.y, request.collector.position.z]
    target_pos = [request.target_debris.position.x, request.target_debris.position.y, request.target_debris.position.z]

    navigation_plan = navigation_engine.calculate_safe_path(
        start_pos=start_pos,
        target_pos=target_pos,
        obstacle_positions=obstacle_coords,
        safety_radius=10.0
    )
    print("Nav Plan Result:", navigation_plan)
    # 4. הכנת הנתונים לשליחה חזרה ללקוח (Unity)
    obstacles_list = []
    for obs in obstacles_positions:
        obstacles_list.append({
            "name": obs["name"].strip(),
            "x": obs["position_km"][0],
            "y": obs["position_km"][1],
            "z": obs["position_km"][2]
        })

    return {
        "physics_burn_plan": burn_plan,
        "navigation_plan": navigation_plan,
        "obstacles": obstacles_list
    }