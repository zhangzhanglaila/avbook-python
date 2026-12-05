"""清理数据库中不完整的记录"""
from app.database import SessionLocal
from app.models import (
    Movie, Star, Director, Studio,
    Label, Series, LegacyJavbusMovie, JavbusMagnet,
    JavlibMovie, Crawler404
)


class CleanupCrawler:
    def __init__(self):
        self.db = SessionLocal()
        self.log = []

    def run(self):
        self.log.append("[Cleanup] 开始清理不完整数据...")

        # 1. 清理导演名为空的记录
        empty_directors = self.db.query(Director).filter(
            (Director.director_name == None) | (Director.director_name == "")
        ).count()
        if empty_directors > 0:
            self.db.query(Director).filter(
                (Director.director_name == None) | (Director.director_name == "")
            ).delete(synchronize_session=False)
            self.log.append(f"[Cleanup] 删除 {empty_directors} 条空导演记录")

        # 2. 清理片商名为空的记录
        empty_studios = self.db.query(Studio).filter(
            (Studio.studio_name == None) | (Studio.studio_name == "")
        ).count()
        if empty_studios > 0:
            self.db.query(Studio).filter(
                (Studio.studio_name == None) | (Studio.studio_name == "")
            ).delete(synchronize_session=False)
            self.log.append(f"[Cleanup] 删除 {empty_studios} 条空片商记录")

        # 3. 清理发行商名为空的记录
        empty_labels = self.db.query(Label).filter(
            (Label.label_name == None) | (Label.label_name == "")
        ).count()
        if empty_labels > 0:
            self.db.query(Label).filter(
                (Label.label_name == None) | (Label.label_name == "")
            ).delete(synchronize_session=False)
            self.log.append(f"[Cleanup] 删除 {empty_labels} 条空发行商记录")

        # 4. 清理系列名为空的记录
        empty_series = self.db.query(Series).filter(
            (Series.series_name == None) | (Series.series_name == "")
        ).count()
        if empty_series > 0:
            self.db.query(Series).filter(
                (Series.series_name == None) | (Series.series_name == "")
            ).delete(synchronize_session=False)
            self.log.append(f"[Cleanup] 删除 {empty_series} 条空系列记录")

        # 5. 清理女优名为空的记录
        empty_stars = self.db.query(Star).filter(
            (Star.star_name == None) | (Star.star_name == "")
        ).count()
        if empty_stars > 0:
            self.db.query(Star).filter(
                (Star.star_name == None) | (Star.star_name == "")
            ).delete(synchronize_session=False)
            self.log.append(f"[Cleanup] 删除 {empty_stars} 条空女优记录")

        # 6. 清理没有类别或没有演员的 AVMOO 影片
        # Genre 和 JAV_Idols 存储为 bracket 格式: [id1][id2]
        all_movies = self.db.query(Movie).all()
        incomplete_movies = 0
        for movie in all_movies:
            genre_empty = not movie.Genre or movie.Genre.strip() == ""
            idols_empty = not movie.JAV_Idols or movie.JAV_Idols.strip() == ""
            if genre_empty or idols_empty:
                self.db.delete(movie)
                incomplete_movies += 1
        if incomplete_movies > 0:
            self.log.append(f"[Cleanup] 删除 {incomplete_movies} 条不完整 AVMOO 影片（无类别或无演员）")

        # 7. 清理 JavBus 中没有 gid 的影片及其磁力链接
        javbus_no_gid = self.db.query(LegacyJavbusMovie).filter(
            (LegacyJavbusMovie.gid == None) | (LegacyJavbusMovie.gid == "")
        ).all()
        if javbus_no_gid:
            for movie in javbus_no_gid:
                # 删除关联的磁力链接
                self.db.query(JavbusMagnet).filter(
                    JavbusMagnet.censored_id == movie.censored_id
                ).delete(synchronize_session=False)
                self.db.delete(movie)
            self.log.append(f"[Cleanup] 删除 {len(javbus_no_gid)} 条无 gid 的 JavBus 影片及磁力链接")

        # 8. 清理 JAVLibrary 中没有评分的影片
        javlib_no_score = self.db.query(JavlibMovie).filter(
            (JavlibMovie.score == None) | (JavlibMovie.score == "")
        ).count()
        if javlib_no_score > 0:
            self.db.query(JavlibMovie).filter(
                (JavlibMovie.score == None) | (JavlibMovie.score == "")
            ).delete(synchronize_session=False)
            self.log.append(f"[Cleanup] 删除 {javlib_no_score} 条无评分的 JAVLibrary 影片")

        self.db.commit()

        # 统计最终结果
        stats = {
            "AVMOO 影片": self.db.query(Movie).count(),
            "AVMOO 女优": self.db.query(Star).count(),
            "AVMOO 导演": self.db.query(Director).count(),
            "AVMOO 片商": self.db.query(Studio).count(),
            "AVMOO 发行商": self.db.query(Label).count(),
            "AVMOO 系列": self.db.query(Series).count(),
            "JavBus 影片": self.db.query(LegacyJavbusMovie).count(),
            "JavBus 磁力": self.db.query(JavbusMagnet).count(),
            "JAVLibrary 影片": self.db.query(JavlibMovie).count(),
        }

        self.log.append("[Cleanup] 清理完成，剩余数据:")
        for name, count in stats.items():
            self.log.append(f"  {name}: {count}")

        return self.log

    def close(self):
        self.db.close()
