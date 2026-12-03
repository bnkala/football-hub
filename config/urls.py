"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from clubs.views import ClubViewSet
from leagues.views import LeagueViewSet
from players.views import PlayerViewSet
from managers.views import ManagerViewSet
from stadiums.views import StadiumViewSet
from fixtures.views import MatchViewSet
from competitions.views import CompetitionViewSet, SeasonViewSet, CompetitionEntryViewSet, KnockoutRoundViewSet, CompetitionGroupViewSet

router = DefaultRouter()

router.register(
    "leagues",
    LeagueViewSet,
    basename="league",
)

router.register(
    "clubs",
    ClubViewSet,
    basename="club",
)

router.register(
    "players",
    PlayerViewSet,
    basename="player",
)

router.register(
    "managers",
    ManagerViewSet,
    basename="manager",
)

router.register(
    "stadiums",
    StadiumViewSet,
    basename="stadium",
)

router.register(
    "fixtures",
    MatchViewSet,
    basename="fixture",
)

router.register(
    "competitions",
    CompetitionViewSet,
    basename="competition",
)

router.register(
    "seasons",
    SeasonViewSet,
    basename="season",
)

router.register(
    "competition-entries",
    CompetitionEntryViewSet,
    basename="competition-entry"
)

router.register(
    "knockout-rounds",
    KnockoutRoundViewSet,
    basename="knockout-round",
)

router.register(
    "competition-groups",
    CompetitionGroupViewSet,
    basename="competition-group",
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('config.authentication_urls')),
    path('api/', include(router.urls)),
]
