import numpy as np
from scipy.spatial import Voronoi, KDTree
import networkx as nx
from scipy.interpolate import splprep, splev

def calculate_safe_path(start_pos, target_pos, obstacle_positions, safety_radius=10.0):
    """
    בונה דיאגרמת וורונוי תלת-ממדית סביב המכשולים ומוצאת נתיב בטוח.
    """
    if not obstacle_positions:
        return {"status": "success", "waypoints": [start_pos, target_pos]}

    # 1. הכנת נתוני המכשולים והעץ החיפושי
    points = np.array(obstacle_positions)
    tree = KDTree(points)
    
    # 2. חישוב דיאגרמת וורונוי במרחב
    try:
        vor = Voronoi(points)
    except Exception as e:
        return {"status": "error", "message": f"Voronoi calculation failed: {e}"}

    # 3. בניית גרף (רשת דרכים) מסונן - רק נקודות שרחוקות מ-10 ק"מ ממכשול
    graph = nx.Graph()
    safe_vertices = set()

    for v_id, vertex in enumerate(vor.vertices):
        dist, _ = tree.query(vertex)
        # חישוב המרחק של הצומת ממרכז כדור הארץ (0,0,0)
        dist_from_earth = np.linalg.norm(vertex)
        
        # מוסיפים את הנקודה רק אם היא רחוקה מהזבל וגם מחוץ לכדור הארץ (רדיוס 6500 ק"מ)
        if dist >= safety_radius and dist_from_earth > 6500.0:
            safe_vertices.add(v_id)
            graph.add_node(v_id, pos=vertex)
    # הוספת הקווים (צלעות) המחברים בין הצמתים הבטוחים
    for ridge in vor.ridge_vertices:
        if -1 not in ridge: # -1 אומר שהקו נמשך לאינסוף
            for i in range(len(ridge)):
                u = ridge[i]
                v = ridge[(i + 1) % len(ridge)]
                if u in safe_vertices and v in safe_vertices:
                    p_u, p_v = vor.vertices[u], vor.vertices[v]
                    weight = np.linalg.norm(p_u - p_v)
                    graph.add_edge(u, v, weight=weight)

    if len(graph.nodes) == 0:
        return {"status": "error", "message": "Space is too dense. No safe path exists."}

    # 4. חיבור נקודת ההתחלה והיעד אל רשת הוורונוי שלנו
    def find_closest_node(pos):
        min_dist = float('inf')
        closest = None
        for n in graph.nodes:
            d = np.linalg.norm(graph.nodes[n]['pos'] - pos)
            if d < min_dist:
                min_dist = d
                closest = n
        return closest

    # קודם מוצאים את הצמתים הקרובים ברשת הוורונוי הנקייה
    closest_start = find_closest_node(np.array(start_pos))
    closest_target = find_closest_node(np.array(target_pos))

    # רק אז מוסיפים את נקודות הקצה שלנו לגרף
    start_node, target_node = "START", "TARGET"
    graph.add_node(start_node, pos=np.array(start_pos))
    graph.add_node(target_node, pos=np.array(target_pos))

    # חיבור ההתחלה והסוף אל הצמתים הקרובים ביותר שמצאנו
    graph.add_edge(start_node, closest_start, weight=np.linalg.norm(np.array(start_pos) - graph.nodes[closest_start]['pos']))
    graph.add_edge(target_node, closest_target, weight=np.linalg.norm(np.array(target_pos) - graph.nodes[closest_target]['pos']))
    # 5. ריצת אלגוריתם מסלול קצר ביותר (דייקסטרה מובנה)
    # 5. ריצת אלגוריתם מסלול קצר ביותר (דייקסטרה מובנה) והחלקת המסלול
    try:
        path = nx.shortest_path(graph, source=start_node, target=target_node, weight='weight')
        raw_waypoints = np.array([graph.nodes[n]['pos'] for n in path])
        
        # החלקת העקומה (דורש לפחות 4 נקודות כדי ליצור קשתות תלת-ממדיות יפות)
        if len(raw_waypoints) > 3:
            tck, u = splprep([raw_waypoints[:,0], raw_waypoints[:,1], raw_waypoints[:,2]], s=10.0)
            u_fine = np.linspace(0, 1, 50) # דגימה של 50 נקודות על גבי העקומה החלקה
            x_fine, y_fine, z_fine = splev(u_fine, tck)
            waypoints = [{"x": float(x_fine[i]), "y": float(y_fine[i]), "z": float(z_fine[i])} for i in range(len(x_fine))]
        else:
            waypoints = [{"x": float(w[0]), "y": float(w[1]), "z": float(w[2])} for w in raw_waypoints]
            
        return {"status": "success", "waypoints": waypoints}
    except nx.NetworkXNoPath:
        return {"status": "error", "message": "Path is blocked by safety zones."}
    