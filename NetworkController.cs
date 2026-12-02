using System.Collections;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

[System.Serializable]
public class ObstacleData { public string name; public float x; public float y; public float z; }

[System.Serializable]
public class WaypointData { public float x; public float y; public float z; }

[System.Serializable]
public class NavigationPlan { public string status; public WaypointData[] waypoints; }

[System.Serializable]
public class MissionResponse { public ObstacleData[] obstacles; public NavigationPlan navigation_plan; }

public class NetworkController : MonoBehaviour
{
    private string serverUrl = "http://127.0.0.1:8000/calculate_mission";
    public GameObject collectorPrefab;
    private GameObject activeCollector;
    public GameObject magellanPrefab;
    public GameObject debrisPrefab;
    public LineRenderer pathRenderer;

    private bool environmentInitialized = false;

    void Start()
    {
        // התחלת המערכת: משימה ראשונית קבועה כדי לקבל את המפה והמכשולים מהשרת
        StartCoroutine(GetMissionData(new Vector3(8000, 0, 0), "deb_1", new Vector3(0, 8000, 0)));
    }

    IEnumerator GetMissionData(Vector3 startPos, string targetId, Vector3 targetPos)
    {
        // JSON דינמי - מקבל את הקואורדינטות המעודכנות בכל אינטרציה
        string jsonPayload = $@"{{
            ""collector"": {{""id"": ""sat_1"", ""position"": {{""x"": {startPos.x}, ""y"": {startPos.y}, ""z"": {startPos.z}}}, ""mass"": 500}},
            ""target_debris"": {{""id"": ""{targetId}"", ""position"": {{""x"": {targetPos.x}, ""y"": {targetPos.y}, ""z"": {targetPos.z}}}, ""mass"": 50, ""current_altitude_km"": 800}},
            ""target_perigee_km"": 400
        }}";

        using (UnityWebRequest request = new UnityWebRequest(serverUrl, "POST"))
        {
            byte[] bodyRaw = Encoding.UTF8.GetBytes(jsonPayload);
            request.uploadHandler = new UploadHandlerRaw(bodyRaw);
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "application/json");

            yield return request.SendWebRequest();

            if (request.result == UnityWebRequest.Result.Success)
            {
                MissionResponse response = JsonUtility.FromJson<MissionResponse>(request.downloadHandler.text);
                if (response != null)
                {
                    // מניעת שכפול: יוצרים את הלוויינים ברקע רק בבקשה הראשונה
                    if (!environmentInitialized && response.obstacles != null)
                    {
                        SpawnObstacles(response.obstacles);
                        environmentInitialized = true;
                    }

                    if (response.navigation_plan != null && response.navigation_plan.status == "success")
                    {
                        DrawPath(response.navigation_plan.waypoints);

                        if (activeCollector == null && collectorPrefab != null)
                        {
                            activeCollector = Instantiate(collectorPrefab, startPos, Quaternion.identity);
                        }

                        // מוצאים את המטרה בסצנה ומעבירים אותה לפונקציית התנועה
                        GameObject targetObj = GameObject.Find(targetId);
                        StartCoroutine(MoveCollector(response.navigation_plan.waypoints, targetObj));
                    }
                }
            }
        }
    }

    void SpawnObstacles(ObstacleData[] obstacles)
    {
        foreach (var obs in obstacles)
        {
            Vector3 pos = new Vector3(obs.x, obs.y, obs.z);
            bool isDebris = Random.value > 0.3f;

            if (isDebris && debrisPrefab != null)
            {
                GameObject newObs = Instantiate(debrisPrefab, pos, Quaternion.identity);
                newObs.name = obs.name;

                // גיבוי קוד: מגדיר את התגית אוטומטית גם אם שכחת ב-Inspector
                newObs.tag = "Debris";

                Transform innerCore = newObs.transform.Find("JunkCore");
                if (innerCore != null)
                {
                    float scale = Random.Range(1, 7) * 0.1f;
                    innerCore.localScale = new Vector3(scale, scale, scale);
                }
            }
            else if (!isDebris && magellanPrefab != null)
            {
                GameObject newObs = Instantiate(magellanPrefab, pos, Quaternion.identity);
                newObs.name = obs.name;
            }
        }
    }

    void DrawPath(WaypointData[] waypoints)
    {
        if (pathRenderer == null || waypoints == null || waypoints.Length == 0) return;
        pathRenderer.positionCount = waypoints.Length;
        for (int i = 0; i < waypoints.Length; i++)
        {
            pathRenderer.SetPosition(i, new Vector3(waypoints[i].x, waypoints[i].y, waypoints[i].z));
        }
    }

    IEnumerator MoveCollector(WaypointData[] waypoints, GameObject targetDebris)
    {
        float speed = 1000f;
        float rotationSpeed = 3f;

        foreach (var wp in waypoints)
        {
            Vector3 targetPos = new Vector3(wp.x, wp.y, wp.z);
            while (Vector3.Distance(activeCollector.transform.position, targetPos) > 10f)
            {
                activeCollector.transform.position = Vector3.MoveTowards(activeCollector.transform.position, targetPos, speed * Time.deltaTime);

                Vector3 direction = (targetPos - activeCollector.transform.position).normalized;
                if (direction != Vector3.zero)
                {
                    Quaternion lookRotation = Quaternion.LookRotation(direction);
                    activeCollector.transform.rotation = Quaternion.Slerp(activeCollector.transform.rotation, lookRotation, rotationSpeed * Time.deltaTime);
                }
                yield return null;
            }
        }

        // 1. הדיפת המטרה לעבר כדור הארץ
        if (targetDebris != null)
        {
            DeflectTargetDebris(targetDebris);
        }

        // השהייה קטנה של שנייה כדי לראות את אפקט הנפילה
        yield return new WaitForSeconds(1f);

        // 2. חיפוש המטרה החוקית הבאה
        GameObject nextTarget = FindNextValidDebris();
        if (nextTarget != null)
        {
            Debug.Log("Found next LEO target: " + nextTarget.name + ". Requesting new path...");
            // 3. קריאה חוזרת לשרת הפייתון עם נקודת ההתחלה והיעד החדשים (לולאה אוטונומית)
            StartCoroutine(GetMissionData(activeCollector.transform.position, nextTarget.name, nextTarget.transform.position));
        }
        else
        {
            Debug.Log("No more valid targets in LEO range. Space is clean!");
        }
    }

    void DeflectTargetDebris(GameObject targetDebris)
    {
        // 1. הסרת התגית כדי שהלולאה האוטונומית תתעלם מהזבל הזה בזמן שהוא נופל
        targetDebris.tag = "Untagged";

        Rigidbody rb = targetDebris.GetComponent<Rigidbody>();
        if (rb == null) rb = targetDebris.AddComponent<Rigidbody>();
        rb.useGravity = false;

        // 2. חישוב הכיוון המדויק למרכז כדור הארץ
        Vector3 pushDirection = (Vector3.zero - targetDebris.transform.position).normalized;

        // 3. הגדלנו את כוח המכה פי 5 כדי שיעוף מהר יותר לאטמוספירה ויושמד
        rb.AddForce(pushDirection * 10000f, ForceMode.Impulse);

        // 4. חיבור סקריפט השריפה
        if (targetDebris.GetComponent<DebrisPhysics>() == null)
        {
            targetDebris.AddComponent<DebrisPhysics>();
        }
    }

    GameObject FindNextValidDebris()
    {
        GameObject[] allDebris = GameObject.FindGameObjectsWithTag("Debris");
        GameObject closestValidDebris = null;
        float minDistanceToCollector = float.MaxValue;

        foreach (GameObject debris in allDebris)
        {
            float distFromEarth = Vector3.Distance(Vector3.zero, debris.transform.position);

            // סינון: רק זבל ברצועת הגובה של 500-1000 ק"מ
            if (distFromEarth >= 6871f && distFromEarth <= 7371f)
            {
                float distToCollector = Vector3.Distance(activeCollector.transform.position, debris.transform.position);
                if (distToCollector < minDistanceToCollector)
                {
                    minDistanceToCollector = distToCollector;
                    closestValidDebris = debris;
                }
            }
        }
        return closestValidDebris;
    }
}