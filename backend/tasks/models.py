from django.db import models

class Task(models.Model):
    title = models.CharField(max_length=255)
    due_date = models.DateField(null=True, blank=True)
    estimated_hours = models.FloatField(null=True, blank=True)
    importance = models.IntegerField(default=5)
    # This field is not strictly used in the algorithm – we mostly operate on
    # the JSON payload – but it keeps the model realistic.
    dependencies = models.ManyToManyField('self', symmetrical=False, blank=True, related_name='blocked_by')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title