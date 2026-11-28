from django.db import models


class VideoCategories(models.TextChoices):
    ACTION = "action", "Action"
    ADULT = "adult", "Adult"
    ADVENTURE = "adventure", "Adventure"
    ANIMATION = "animation", "Animation"
    BIOGRAPHY = "biography", "Biography"
    COMEDY = "comedy", "Comedy"
    CRIME = "crime", "Crime"
    DOCUMENTARY = "documentary", "Documentary"
    DRAMA = "drama", "Drama"
    FAMILY = "family", "Family"
    FANTASY = "fantasy", "Fantasy"
    FILM_NOIR = "film-noir", "Film-Noir"
    GAME_SHOW = "game-show", "Game-Show"
    HISTORY = "history", "History"
    HORROR = "horror", "Horror"
    MUSIC = "music", "Music"
    MUSICAL = "musical", "Musical"
    MYSTERY = "mystery", "Mystery"
    NEWS = "news", "News"
    REALITY_TV = "reality-tv", "Reality-TV"
    ROMANCE = "romance", "Romance"
    SCI_FI = "sci-fi", "Sci-Fi"
    SHORT = "short", "Short"
    SPORT = "sport", "Sport"
    TALK_SHOW = "talk-show", "Talk-Show"
    THRILLER = "thriller", "Thriller"
    WAR = "war", "War"
    WESTERN = "western", "Western"



class Video(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    title = models.CharField(
        max_length=255,
    )
    description = models.TextField(max_length=500, default="")
    category = models.CharField(max_length=20, choices=VideoCategories.choices)
    thumbnail = models.FileField(upload_to="thumbnails", blank=True)
    video_file = models.FileField(upload_to="videos")
    
    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} {self.created_at}"