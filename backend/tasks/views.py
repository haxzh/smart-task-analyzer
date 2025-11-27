from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .serializers import TaskInputSerializer
from .scoring import score_tasks


@api_view(['POST'])
def analyze_tasks(request):
    """Analyze and score a list of tasks.

    Expected payload:
    {
      "strategy": "smart_balance" | "fastest_wins" | "high_impact" | "deadline_driven",
      "tasks": [ { ...task fields... } ]
    }
    """
    strategy = request.data.get("strategy", "smart_balance")
    raw_tasks = request.data.get("tasks")
    if raw_tasks is None:
        return Response(
            {"detail": "Missing 'tasks' list in request body."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = TaskInputSerializer(data=raw_tasks, many=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    tasks_data = serializer.validated_data
    # Convert DateField objects back to ISO string for the scoring module
    for t in tasks_data:
        if isinstance(t.get("due_date"), (str, type(None))):
            continue
        due = t["due_date"]
        t["due_date"] = due.isoformat()

    scored, meta = score_tasks(tasks_data, strategy=strategy)
    return Response(
        {
            "meta": meta,
            "tasks": scored,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['GET', 'POST'])
def suggest_tasks(request):
    """Return top 3 suggested tasks.

    Two modes:
    - POST with same payload as /analyze/ (we reuse the scoring logic)
    - GET returns 400 with a helpful message, to keep the API explicit.
    """
    if request.method == 'GET':
        return Response(
            {
                "detail": "Use POST with a JSON body containing 'tasks' to get suggestions.",
                "example_payload": {
                    "strategy": "smart_balance",
                    "tasks": [
                        {
                            "title": "Fix login bug",
                            "due_date": "2025-11-30",
                            "estimated_hours": 3,
                            "importance": 8,
                            "dependencies": []
                        }
                    ]
                }
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    strategy = request.data.get("strategy", "smart_balance")
    raw_tasks = request.data.get("tasks")
    if raw_tasks is None:
        return Response(
            {"detail": "Missing 'tasks' list in request body."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = TaskInputSerializer(data=raw_tasks, many=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    tasks_data = serializer.validated_data
    for t in tasks_data:
        if isinstance(t.get("due_date"), (str, type(None))):
            continue
        due = t["due_date"]
        t["due_date"] = due.isoformat()

    scored, meta = score_tasks(tasks_data, strategy=strategy)
    top3 = scored[:3]
    return Response(
        {
            "meta": {**meta, "suggested_count": len(top3)},
            "tasks": top3,
        },
        status=status.HTTP_200_OK,
    )