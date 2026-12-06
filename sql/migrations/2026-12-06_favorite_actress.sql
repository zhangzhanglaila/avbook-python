-- 2026-12-06 收藏夹支持「演员」分类
--
-- 背景：原收藏夹只存影片（avbook_favorite_movie，主键 category_id + code_36）。
-- 新增演员收藏后，分类表需要区分类型，否则同一个 code_36 在两个维度上会撞车。
--
-- 这段是可重复执行的：ADD COLUMN 前先查 information_schema，
-- 已经加过就执行 DO 0，不会中途报错中断初始化脚本。

SET @has_kind := (
    SELECT COUNT(*) FROM information_schema.columns
    WHERE table_schema = DATABASE()
      AND table_name   = 'avbook_favorite_category'
      AND column_name  = 'kind'
);
SET @ddl := IF(@has_kind = 0,
    'ALTER TABLE avbook_favorite_category ADD COLUMN kind VARCHAR(10) NOT NULL DEFAULT ''movie'' COMMENT ''movie=影片分类，actress=演员分类''',
    'DO 0');
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

CREATE TABLE IF NOT EXISTS avbook_favorite_actress (
  category_id INT NOT NULL,
  star_id     VARCHAR(20) NOT NULL COMMENT '对应 avbook_star.code_36',
  PRIMARY KEY (category_id, star_id),
  KEY idx_star (star_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='收藏夹里的演员';

-- 演员分类（已存在则跳过）
INSERT INTO avbook_favorite_category (name, sort_order, kind)
SELECT '我喜欢的演员', 1, 'actress'
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM avbook_favorite_category WHERE name = '我喜欢的演员' AND kind = 'actress'
);
