from django.shortcuts import render
from django.views.decorators.cache import never_cache
from .models import CommandLog

@never_cache
def chat_view(request):
    return render(request, 'copilot/chat.html')

@never_cache
def history_view(request):
    logs = CommandLog.objects.all()[:20]
    return render(request, 'copilot/history.html', {'logs': logs})
