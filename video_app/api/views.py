from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView


class VideoListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    
    
    
    
    
class VideoDetailView(APIView):
    permission_classes = [IsAuthenticated]
