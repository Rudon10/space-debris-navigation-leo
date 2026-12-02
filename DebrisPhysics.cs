using UnityEngine;

public class DebrisPhysics : MonoBehaviour
{
    private float atmosphereRadius = 6500f; // גבול האטמוספירה העליונה (6371 ק"מ רדיוס כדור הארץ + 129 ק"מ)

    void Update()
    {
        // בדיקת מרחק האובייקט ממרכז הפלנטה
        if (Vector3.Distance(Vector3.zero, transform.position) < atmosphereRadius)
        {
            Debug.Log(gameObject.name + " has burned up in the atmosphere!");
            // בשלב מתקדם נוסיף פה Instantiate לאפקט אש/פיצוץ
            Destroy(gameObject);
        }
    }
}