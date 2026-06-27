"""High-priority crawl pipeline: target AVMOO movies first, then backfill magnets."""
import os

from app.crawlers.javbus import JavbusCrawler
from app.crawlers.star_movies import StarMoviesCrawler
from app.models import AvmooMovie, AvmooStar


DEFAULT_FEMALE_ON_TOP_GENRE_IDS = ["8cb503f3126ac8dd", "qmnrjgn"]


class LiveLog(list):
    """List-like log sink that also streams lines to stdout for long runs."""

    streamed = True

    def append(self, item):
        print(item, flush=True)
        super().append(item)

    def extend(self, items):
        for item in items:
            self.append(item)


def _env_list(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name, "")
    if not value.strip():
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


class PriorityCrawler:
    """Crawl all configured priority movies and their matching magnets."""

    def __init__(self):
        self.log: list[str] = LiveLog()

    def _add_targets(self, target_movie_ids: set[str], movie_ids: list[str], limit: int | None):
        for movie_id in movie_ids:
            if self._limit_reached(target_movie_ids, limit):
                return
            target_movie_ids.add(movie_id)

    def _limit_reached(self, target_movie_ids: set[str], limit: int | None) -> bool:
        return limit is not None and len(target_movie_ids) >= limit

    def _local_genre_movie_ids(self, crawler: StarMoviesCrawler, genre_ids: list[str], limit: int | None) -> list[str]:
        movie_ids: set[str] = set()
        for genre_id in genre_ids:
            rows = crawler.db.query(AvmooMovie.code_36).filter(
                AvmooMovie.Genre.like(f"%[{genre_id}]%")
            ).all()
            for row in rows:
                movie_ids.add(row[0])
                if self._limit_reached(movie_ids, limit):
                    return sorted(movie_ids)
        return sorted(movie_ids)

    def _local_star_movie_ids(self, crawler: StarMoviesCrawler, star_names: list[str], limit: int | None) -> list[str]:
        movie_ids: set[str] = set()
        if not star_names:
            return []

        stars = crawler.db.query(AvmooStar).filter(AvmooStar.star_name.in_(star_names)).all()
        for star in stars:
            rows = crawler.db.query(AvmooMovie.code_36).filter(
                AvmooMovie.JAV_Idols.like(f"%[{star.code_36}]%")
            ).all()
            for row in rows:
                movie_ids.add(row[0])
                if self._limit_reached(movie_ids, limit):
                    return sorted(movie_ids)
        return sorted(movie_ids)

    async def run(self, max_count: int = 0) -> list[str]:
        """Run the full target pipeline.

        max_count <= 0 means no limit. A positive value is a total target cap
        for smoke tests, then the selected target set is sent to JavBus.
        """
        genre_ids = _env_list("AVBOOK_FEMALE_ON_TOP_GENRE_IDS", DEFAULT_FEMALE_ON_TOP_GENRE_IDS)
        limit = max_count if max_count and max_count > 0 else None

        star_crawler = StarMoviesCrawler()
        star_crawler.log = self.log
        target_movie_ids: set[str] = set()
        try:
            self.log.append("[priority_all] Start: female-on-top genres + favorite actors")
            self.log.append(f"[priority_all] Female-on-top genre IDs: {', '.join(genre_ids)}")

            local_genre_movies = self._local_genre_movie_ids(star_crawler, genre_ids, limit)
            self._add_targets(target_movie_ids, local_genre_movies, limit)
            self.log.append(f"[priority_all] Local female-on-top movies: {len(local_genre_movies)}")

            if not self._limit_reached(target_movie_ids, limit):
                genre_movies = await star_crawler.crawl_genre_movies(genre_ids, max_movies=limit)
                self._add_targets(target_movie_ids, genre_movies, limit)
            else:
                self.log.append("[priority_all] Target cap reached; skip remote genre crawl")

            favorite_star_names = star_crawler.get_favorite_star_names()
            self.log.append(f"[priority_all] Favorite actor names: {len(favorite_star_names)}")

            if not self._limit_reached(target_movie_ids, limit):
                local_favorite_movies = self._local_star_movie_ids(star_crawler, favorite_star_names, limit)
                self._add_targets(target_movie_ids, local_favorite_movies, limit)
                self.log.append(f"[priority_all] Local favorite actor movies: {len(local_favorite_movies)}")
            else:
                self.log.append("[priority_all] Target cap reached; skip local favorite actor scan")

            if not self._limit_reached(target_movie_ids, limit):
                favorite_movies = await star_crawler.crawl_favorite_stars(max_movies_per_star=limit)
                self._add_targets(target_movie_ids, favorite_movies, limit)
            else:
                self.log.append("[priority_all] Target cap reached; skip remote favorite actor crawl")

            if star_crawler.log is not self.log:
                self.log.extend(star_crawler.log)
        finally:
            await star_crawler.close_browser()
            star_crawler.close()

        if not target_movie_ids:
            self.log.append("[priority_all] No target movies found; skip magnet backfill")
            return self.log

        javbus = JavbusCrawler()
        javbus.log = self.log
        try:
            self.log.append(f"[priority_all] Target movies: {len(target_movie_ids)}; start magnet backfill")
            magnet_logs = await javbus.run_for_avmoo(max_count=0, code_36_list=sorted(target_movie_ids))
            if magnet_logs is not self.log:
                self.log.extend(magnet_logs)
        finally:
            javbus.close()

        self.log.append("[priority_all] Complete")
        return self.log

    def close(self):
        pass
