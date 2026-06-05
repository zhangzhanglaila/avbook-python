USE avbook;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_movie` (
    `code_36` VARCHAR(6) NOT NULL,
    `code_10` INT,
    `censored_id` VARCHAR(20),
    `movie_title` VARCHAR(500),
    `movie_pic_cover` VARCHAR(500),
    `release_date` VARCHAR(20),
    `movie_length` VARCHAR(10),
    `Director` VARCHAR(6),
    `Studio` VARCHAR(6),
    `Label` VARCHAR(6),
    `Series` VARCHAR(6),
    `Genre` TEXT,
    `JAV_Idols` TEXT,
    `have_mg` INT DEFAULT 0,
    `have_file` INT DEFAULT 0,
    `have_hd` INT DEFAULT 0,
    `have_sub` INT DEFAULT 0,
    `favorite` INT DEFAULT 0,
    `wanted` INT DEFAULT 0,
    `watched` INT DEFAULT 0,
    `owned` INT DEFAULT 0,
    `visited` INT DEFAULT 0,
    `magnet_date` VARCHAR(30),
    `sample_dmm` TEXT,
    `blogjav_img` VARCHAR(500),
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_star` (
    `code_36` VARCHAR(6) NOT NULL,
    `code_10` INT,
    `star_name` VARCHAR(100),
    `star_pic` VARCHAR(500),
    `birthday` VARCHAR(20),
    `age` VARCHAR(10),
    `cupsize` VARCHAR(5),
    `height` VARCHAR(10),
    `bust` VARCHAR(10),
    `waist` VARCHAR(10),
    `hips` VARCHAR(10),
    `hometown` VARCHAR(100),
    `hobby` VARCHAR(200),
    `file_num` INT DEFAULT 0,
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_director` (
    `code_36` VARCHAR(6) NOT NULL,
    `code_10` INT,
    `director_name` VARCHAR(100),
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_studio` (
    `code_36` VARCHAR(6) NOT NULL,
    `code_10` INT,
    `studio_name` VARCHAR(100),
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_label` (
    `code_36` VARCHAR(6) NOT NULL,
    `code_10` INT,
    `label_name` VARCHAR(100),
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_series` (
    `code_36` VARCHAR(6) NOT NULL,
    `code_10` INT,
    `series_name` VARCHAR(100),
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_avmoo_genre` (
    `genre_code` VARCHAR(10) NOT NULL,
    `genre_dsce` VARCHAR(100),
    PRIMARY KEY (`genre_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_javbus_movie` (
    `censored_id` VARCHAR(20) NOT NULL,
    `gid` VARCHAR(20),
    `movie_title` VARCHAR(500),
    `movie_pic_cover` VARCHAR(500),
    `release_date` VARCHAR(20),
    `movie_length` VARCHAR(10),
    `Director` VARCHAR(100),
    `Studio` VARCHAR(100),
    `Label` VARCHAR(100),
    `Series` VARCHAR(100),
    `avmoo_code_36` VARCHAR(6),
    `Similar` TEXT,
    PRIMARY KEY (`censored_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_javbus_magnet` (
    `magnet_xt` VARCHAR(100) NOT NULL,
    `gid` VARCHAR(20) NOT NULL,
    `magnet_name` VARCHAR(500),
    `magnet_type` VARCHAR(50),
    `magnet_date` VARCHAR(30),
    `have_hd` INT DEFAULT 0,
    `have_sub` INT DEFAULT 0,
    `download_status` INT DEFAULT 0,
    PRIMARY KEY (`magnet_xt`, `gid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_javlib_movie` (
    `code_36` VARCHAR(6) NOT NULL,
    `censored_id` VARCHAR(20),
    `movie_title` VARCHAR(500),
    `movie_pic_cover` VARCHAR(500),
    `score` VARCHAR(10),
    `userswanted` INT DEFAULT 0,
    `userswatched` INT DEFAULT 0,
    `usersowned` INT DEFAULT 0,
    `comments` INT DEFAULT 0,
    PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `avbook_crawler_404` (
    `intable_name` VARCHAR(50) NOT NULL,
    `code_36` VARCHAR(6) NOT NULL,
    PRIMARY KEY (`intable_name`, `code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
