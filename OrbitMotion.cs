using UnityEngine;

public class OrbitMotion : MonoBehaviour
{
    private Vector3 orbitAxis;
    private float orbitSpeed;

    void Start()
    {
        // הגרלת ציר סיבוב ייחודי לכל אובייקט כדי שכל אחד יקיף בזווית ומישור אחרים
        orbitAxis = Random.onUnitSphere;

        // הגרלת מהירות הקפה (אפשר לשחק עם הערכים כדי להאיץ או להאט)
        orbitSpeed = Random.Range(10f, 30f);
    }

    void Update()
    {
        // סיבוב האובייקט סביב מרכז כדור הארץ (0,0,0) לאורך הציר שנבחר
        transform.RotateAround(Vector3.zero, orbitAxis, orbitSpeed * Time.deltaTime);
    }
}