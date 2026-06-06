from django.db import models

class CommandLog(models.Model):
    command   = models.TextField()
    response  = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering  = ['-timestamp']
        db_table  = 'command_log'

    def __str__(self):
        return f"{self.command[:60]} @ {self.timestamp:%Y-%m-%d %H:%M:%S}"
