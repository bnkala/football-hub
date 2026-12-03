from django.shortcuts import render

from rest_framework.viewsets import ModelViewSet

from config.permissions import IsStaffOrReadOnly

from .models import League
from .serializers import LeagueSerializer
# Create your views here.


class LeagueViewSet(ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = League.objects.all()
    serializer_class = LeagueSerializer

    