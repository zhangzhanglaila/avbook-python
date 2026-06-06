mysqldump: [Warning] Using a password on the command line interface can be insecure.
-- MySQL dump 10.13  Distrib 5.7.44, for Linux (x86_64)
--
-- Host: localhost    Database: avbook
-- ------------------------------------------------------
-- Server version	5.7.44

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `avbook_avmoo_director`
--

DROP TABLE IF EXISTS `avbook_avmoo_director`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_director` (
  `code_36` varchar(6) NOT NULL,
  `code_10` bigint(20) DEFAULT NULL,
  `director_name` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_director`
--

LOCK TABLES `avbook_avmoo_director` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_director` DISABLE KEYS */;
INSERT INTO `avbook_avmoo_director` VALUES ('07ff87',524167,''),('1f0ed5',2035413,''),('2f92ef',3117807,''),('3049c8',3164616,''),('3196f9',3249913,''),('397ff9',3768313,''),('3daff7',4042743,''),('45f082',4583554,''),('524cbe',5393598,''),('6f36b3',7288499,''),('6fd7ef',7329775,''),('78e081',7921793,''),('98a218',10002968,''),('a8a139',11051321,''),('ab15e2',11212258,''),('b8b2bd',12104381,''),('c6b803',13023235,''),('c70fc0',13045696,''),('e1b763',14792547,''),('e4c01e',14991390,''),('e4f8a8',15005864,''),('ea1b9e',15342494,''),('edb47f',15578239,''),('f05728',15750952,'');
/*!40000 ALTER TABLE `avbook_avmoo_director` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_avmoo_genre`
--

DROP TABLE IF EXISTS `avbook_avmoo_genre`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_genre` (
  `genre_code` varchar(10) NOT NULL,
  `genre_dsce` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`genre_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_genre`
--

LOCK TABLES `avbook_avmoo_genre` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_genre` DISABLE KEYS */;
/*!40000 ALTER TABLE `avbook_avmoo_genre` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_avmoo_label`
--

DROP TABLE IF EXISTS `avbook_avmoo_label`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_label` (
  `code_36` varchar(6) NOT NULL,
  `code_10` bigint(20) DEFAULT NULL,
  `label_name` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_label`
--

LOCK TABLES `avbook_avmoo_label` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_label` DISABLE KEYS */;
/*!40000 ALTER TABLE `avbook_avmoo_label` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_avmoo_movie`
--

DROP TABLE IF EXISTS `avbook_avmoo_movie`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_movie` (
  `code_36` varchar(6) NOT NULL,
  `code_10` bigint(20) DEFAULT NULL,
  `censored_id` varchar(20) DEFAULT NULL,
  `movie_title` varchar(500) DEFAULT NULL,
  `movie_pic_cover` varchar(500) DEFAULT NULL,
  `release_date` varchar(20) DEFAULT NULL,
  `movie_length` varchar(10) DEFAULT NULL,
  `Director` varchar(6) DEFAULT NULL,
  `Studio` varchar(6) DEFAULT NULL,
  `Label` varchar(6) DEFAULT NULL,
  `Series` varchar(6) DEFAULT NULL,
  `Genre` text,
  `JAV_Idols` text,
  `have_mg` int(11) DEFAULT '0',
  `have_file` int(11) DEFAULT '0',
  `have_hd` int(11) DEFAULT '0',
  `have_sub` int(11) DEFAULT '0',
  `favorite` int(11) DEFAULT '0',
  `wanted` int(11) DEFAULT '0',
  `watched` int(11) DEFAULT '0',
  `owned` int(11) DEFAULT '0',
  `visited` int(11) DEFAULT '0',
  `magnet_date` varchar(30) DEFAULT NULL,
  `sample_dmm` text,
  `blogjav_img` varchar(500) DEFAULT NULL,
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_movie`
--

LOCK TABLES `avbook_avmoo_movie` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_movie` DISABLE KEYS */;
INSERT INTO `avbook_avmoo_movie` VALUES ('00e389',14911814,'TOTTE-322','TOTTE-322 プリ尻ビキニギャルが汗だくアナルを嗅がれ舐められ大赤面！肛門クンニの虜になって尻穴＊ひくひく生ハメ中出しSEXしちゃった発情サマービッチちゃん 撮って出し！マジックミラー号～かりん編～','https://jp.netcdn.space/digital/video/1totte00322/1totte00322pl.jpg','2026-05-01','78','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('02614c',39930938,'AQUCO-181','AQUCO-181 【VR】「ひのりで頭いっぱいにしてくれなきゃヤダよ？」甘トロボイスと小悪魔笑顔で脳まで●す囁き特化VR 浦上ひのり','https://jp.netcdn.space/digital/video/aquco00181/aquco00181pl.jpg','2026-05-01','74','397ff9','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('033833',54014902,'HAME-076','HAME-076 痴〇蟻地獄 伝染⇒増殖する集団獣欲！絶対に逃げられない男たちのテリトリーで汗臭い労働者たちに‘生チ〇ポ慰み’される勤務中女～事務員B子編～','https://jp.netcdn.space/digital/video/1hame00076/1hame00076pl.jpg','2026-05-01','53','edb47f','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('060e28',101591144,'UMD-1004','UMD-1004 【実録浮気現場】不倫に沼るスキモノ不貞妻','https://jp.netcdn.space/digital/video/125umd01004/125umd01004pl.jpg','2026-05-01','119','e4f8a8','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('07edf2',133034585,'TOTTE-321','TOTTE-321 プリ尻ビキニギャルが汗だくアナルを嗅がれ舐められ大赤面！肛門クンニの虜になって尻穴＊ひくひく生ハメ中出しSEXしちゃった発情サマービッチちゃん 撮って出し！マジックミラー号～ひまり編～','https://jp.netcdn.space/digital/video/1totte00321/1totte00321pl.jpg','2026-05-01','87','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('0f76a3',259433340,'SEVEN-034','SEVEN-034 灯りが落ちる前に 交わらない想いがひとつの夜に溶けていく 桐香ゆうり','https://jp.netcdn.space/digital/video/1seven00034/1seven00034pl.jpg','2026-05-01','38','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('12f784',318211291,'MMRAA-385','MMRAA-385 明川花音 コスって！恋して！','https://jp.netcdn.space/digital/video/406mmraa00385/406mmraa00385pl.jpg','2026-05-01','111','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('1a3035',439366933,'HAME-077','HAME-077 痴〇蟻地獄 伝染⇒増殖する集団獣欲！絶対に逃げられない男たちのテリトリーで汗臭い労働者たちに‘生チ〇ポ慰み’される勤務中女～保健営業員A子編～','https://jp.netcdn.space/digital/video/1hame00077/1hame00077pl.jpg','2026-05-01','47','edb47f','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('1bcbbf',466337612,'TOTTE-323','TOTTE-323 プリ尻ビキニギャルが汗だくアナルを嗅がれ舐められ大赤面！肛門クンニの虜になって尻穴＊ひくひく生ハメ中出しSEXしちゃった発情サマービッチちゃん 撮って出し！マジックミラー号～あず編～','https://jp.netcdn.space/digital/video/1totte00323/1totte00323pl.jpg','2026-05-01','71','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('1c7818',477632729,'MMRAA-382','MMRAA-382 真白なの 欲望のスイッチ','https://jp.netcdn.space/digital/video/406mmraa00382/406mmraa00382pl.jpg','2026-05-01','86','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('22c3a8',583247946,'BMW-358','BMW-358 しなる曲線美ボディ！イキ顔！弾けるおっぱい！限界突破FUCK 立ちバック痙攣エビ反り101連発！ Vol.2','https://jp.netcdn.space/digital/video/bmw00358/bmw00358pl.jpg','2026-05-01','239','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('25565d',626416990,'MARAA-224','MARAA-224 桜乃りっか 恋色どみねーと！','https://jp.netcdn.space/digital/video/406maraa00224/406maraa00224pl.jpg','2026-05-01','94','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('2937af',691515238,'MBRAA-348','MBRAA-348 山田瑠夏 萌え声バイブレーション！','https://jp.netcdn.space/digital/video/406mbraa00348/406mbraa00348pl.jpg','2026-05-01','79','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('312794',824677580,'UMD-1003','UMD-1003 素股プレイでハプニング！！妹とセックスの練習中に間違ってヌルンと挿入！！ 12 北岡果林','https://jp.netcdn.space/digital/video/125umd01003/125umd01003pl.jpg','2026-05-01','116','e4f8a8','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('35b373',900952935,'CAWD-949','CAWD-949 朝起きると山積みの使用済みコンドームと全裸の伊藤さん（同僚） 泥●して記憶がない…おっぱい丸出し寝姿がエロくてもう1発ヤッたらフィット感ヤバすぎてハメ倒しゴム切れナマ中出し 伊藤舞雪','https://jp.netcdn.space/digital/video/cawd00949/cawd00949pl.jpg','2026-05-01','119','c70fc0','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('46d761',1188520236,'DOKS-672','DOKS-672 素人娘の貫通オナホフェラ オクチとオナホ快感2倍で大量口内発射','https://jp.netcdn.space/digital/video/36doks00672/36doks00672pl.jpg','2026-05-01','171',NULL,NULL,NULL,NULL,NULL,NULL,0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('4bd376',1272149732,'AQUCO-179','AQUCO-179 【VR】上品な美人が下品な淫語で罵倒してくる！フェロモンお姉さんのスケベオイルマッサージ調教 美波こづえ','https://jp.netcdn.space/digital/video/aquco00179/aquco00179pl.jpg','2026-05-01','68','3049c8','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('4cb7b2',1287107257,'DVMM-391','DVMM-391 デカ尻アスリート女子大生に即ハメ！バレーボール部教え子のブルマ尻にデカチン激ピストンで痙攣イキさせまくった翌日…発情モード全開で誘惑されて何度も中出しさせられた 本城はな','https://jp.netcdn.space/digital/video/dvmm00391/dvmm00391pl.jpg','2026-05-01','162','e4c01e','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('4f4860',1330143328,'','BRD-016AI 【AIリマスター版】母子相姦遊戯 威厳高き母のエロス 瀬戸恵子','https://jp.netcdn.space/digital/video/brd00016ai/brd00016aipl.jpg','2026-05-01','90','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('535156',1397839497,'CAWD-976','CAWD-976 おじちゃんに埋められたい穴 欲求不満な少女は見ず知らずのオヤジち●ぽのキモい性交にガチハマり 浅海なみ','https://jp.netcdn.space/digital/video/cawd00976/cawd00976pl.jpg','2026-05-01','130','c6b803','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('539414',1402213423,'CAWD-982','CAWD-982 俺の大好きな巨乳ドジっ子幼馴染はエロガキ共のマゾおもちゃにされている。 千葉優花','https://jp.netcdn.space/digital/video/cawd00982/cawd00982pl.jpg','2026-05-01','120','c6b803','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('548040',1417691337,'FKBD-025','FKBD-025 【福袋】制服美少女と性交22時間！Vol.5 シリーズ12タイトルまるごと1374分収録！透明感あふれでる美少女12名','https://jp.netcdn.space/digital/video/24fkbd00025/24fkbd00025pl.jpg','2026-05-01','1374','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('54b03c',1420836003,'AIAS-422','AIAS-422 【AIリマスター版】制服チカン三昧 北原梨奈','https://jp.netcdn.space/digital/video/149aias00422/149aias00422pl.jpg','2026-05-01','55','ab15e2','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('54cb41',1422606786,'BF-764','BF-764 杭打ち騎乗位BEST2 480分','https://jp.netcdn.space/digital/video/bf00764/bf00764pl.jpg','2026-05-01','481','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('55839d',1434688841,'MGR-2603','MGR-2603 人妻ナンパ ザーメン中出し 抑えきれない性欲が高まると街に繰り出しナンパ待ちの貞操観念激薄奥様 お願い！私の子宮の中に生チン入れて激しく突いて濃厚精子発射して','https://jp.netcdn.space/digital/video/165mgr02603/165mgr02603pl.jpg','2026-05-01','151','98a218','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('578f92',1469026909,'AQUBL-025','AQUBL-025 【VR】ドスケベメンヘラ彼女が奏でるオホ声絶頂マゾ豚調教VR 水瀬りた','https://jp.netcdn.space/digital/video/aqubl00025/aqubl00025pl.jpg','2026-05-01','75','3049c8','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('6ed15c',1859214445,'DROP-137','DROP-137 白濁愛液ベットリ！！ 素人娘が初めての黒ディルドオナニー（9）','https://jp.netcdn.space/digital/video/36drop00137/36drop00137pl.jpg','2026-05-01','168','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('7090ee',1888546400,'TLDC-050','TLDC-050 性欲剥き出し山ガール どエロ白目なオフパコ性交 すみれ','https://jp.netcdn.space/digital/video/1tldc00050/1tldc00050pl.jpg','2026-05-01','69','6fd7ef','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('77f187',2012317600,'DVMM-392','DVMM-392 狙われたのは妹のスク水と爆乳 発育を見守り続けた変態兄がついに妹を水着のままハメまくった家庭内近親相姦映像 Rec-3 糸井瑠花','https://jp.netcdn.space/digital/video/dvmm00392/dvmm00392pl.jpg','2026-05-01','169','3196f9','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('7853b6',2018752135,'KING-326','KING-326 湘南ビーチで声をかけたビキニギャルが火照った身体をクールダウンさせる冷感ローションマッサージ体験！体温が下がるはずなのに【こっそり混ぜた媚薬】で性欲が覚醒！敏感になった乳首やクリをいじられ、ガニ股失禁イキ潮噴射！快感に負けて自分からデカチン…～しおり編～','https://jp.netcdn.space/digital/video/1king00326/1king00326pl.jpg','2026-05-01','64','78e081','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('7aff20',2063540440,'DVMM-390','DVMM-390 義妹の愛汁たっぷりオナホマ○コから精子が溢れて飛び出るほどズボズボかき混ぜるち○ぽ挿れっぱなし密着中出し 野宮あん','https://jp.netcdn.space/digital/video/dvmm00390/dvmm00390pl.jpg','2026-05-01','135','e4c01e','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('7c9899',2090375606,'','BRD-010AI 【AIリマスター版】母子相姦遊戯 汚された母 鮎川るい','https://jp.netcdn.space/digital/video/brd00010ai/brd00010aipl.jpg','2026-05-01','90','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('7ce9e9',2095704411,'TLDC-051','TLDC-051 予約が取れないメンエス嬢 射精寸止め裏オプ施術','https://jp.netcdn.space/digital/video/1tldc00051/1tldc00051pl.jpg','2026-05-01','74',NULL,NULL,NULL,NULL,NULL,NULL,0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('80d0ad',2161159558,'MBRAA-347','MBRAA-347 あいみ ばいんばいんバインブレーション！','https://jp.netcdn.space/digital/video/406mbraa00347/406mbraa00347pl.jpg','2026-05-01','101','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('82d71f',2195136300,'UMD-1005','UMD-1005 幸薄め系気弱女子新入社員セクハラ健康診断 2','https://jp.netcdn.space/digital/video/125umd01005/125umd01005pl.jpg','2026-05-01','120','2f92ef','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('82f9e5',2197415354,'BEBL-044','BEBL-044 【VR】服従の品位 山根千芽','https://jp.netcdn.space/digital/video/bebl00044/bebl00044pl.jpg','2026-05-01','42','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('850e9e',2232327756,'WAEW-008','WAEW-008 「私を目で壊してっ！」本能がバグる自撮り淫乱妻オナニー 五芭','https://jp.netcdn.space/digital/video/h_047waew00008/h_047waew00008pl.jpg','2026-05-01','19','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('863e01',2252210674,'DOKS-675','DOKS-675 外人のようにチ〇ポを根元までガッツリ咥えるジャパニーズディープスロート','https://jp.netcdn.space/digital/video/36doks00675/36doks00675pl.jpg','2026-05-01','125','3daff7','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('8c8af8',2357917763,'CD-2600002','CD-2600002 むっちり巨乳奥様12人 5時間 しっとり吸い付く柔肌 揺れ動く乳房完熟豊満ボディーに溺れる激ハメセックス','https://jp.netcdn.space/digital/video/165cd2600002/165cd2600002pl.jpg','2026-05-01','301','07ff87','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('90bf54',2428458207,'KING-327','KING-327 湘南ビーチで声をかけたビキニギャルが火照った身体をクールダウンさせる冷感ローションマッサージ体験！体温が下がるはずなのに【こっそり混ぜた媚薬】で性欲が覚醒！敏感になった乳首やクリをいじられ、ガニ股失禁イキ潮噴射！快感に負けて自分からデカチン…～かな編～','https://jp.netcdn.space/digital/video/1king00327/1king00327pl.jpg','2026-05-01','71','78e081','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('935da7',2472388522,'MBRAA-349','MBRAA-349 望月栞 検証！それイケ！しおりちゃん','https://jp.netcdn.space/digital/video/406mbraa00349/406mbraa00349pl.jpg','2026-05-01','116','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('956696',2506528451,'','BRD-017AI 【AIリマスター版】母子相姦遊戯 踊り子の母 三上夕希','https://jp.netcdn.space/digital/video/brd00017ai/brd00017aipl.jpg','2026-05-01','84','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('95e60c',2514881622,'','BRD-013AI 【AIリマスター版】母子相姦遊戯 剥き出しにされた牙 最後の母と子 松木さやか','https://jp.netcdn.space/digital/video/brd00013ai/brd00013aipl.jpg','2026-05-01','90','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('972e2b',2536385284,'AIAS-380','AIAS-380 【AIリマスター版】激乳クイーン 細川しのぶ','https://jp.netcdn.space/digital/video/149aias00380/149aias00380pl.jpg','2026-05-01','60','1f0ed5','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('9caa2e',2628398808,'DVEH-087','DVEH-087 下半身露出が当たり前になった世界 パンツもスカートも無くなった世界では性器もファッション！綺麗な濡れマ●コは美女、常に勃起チ●ポはイケメンの新価値観！','https://jp.netcdn.space/digital/video/dveh00087/dveh00087pl.jpg','2026-05-01','147','a8a139','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('9dbf34',2646553745,'DVEH-086','DVEH-086 「あんなぁ、ウチのま●こになぁ…中出ししてもええで」関西から来たマセガキは都合が良すぎるオナホ姪っ子 美ノ嶋めぐり','https://jp.netcdn.space/digital/video/dveh00086/dveh00086pl.jpg','2026-05-01','144','ea1b9e','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('a690ca',2794506769,'CAWD-977','CAWD-977 エロすぎて、滅！55cm圧倒的クビレと奇跡の天然Gcupがホンマに良い美少女の、16発顔射ぶっかけポルノ大絶頂覚醒。 本間あさ美','https://jp.netcdn.space/digital/video/cawd00977/cawd00977pl.jpg','2026-05-01','130','c6b803','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('ab3981',2872672637,'','DRPT-106A 合宿中の性欲を荷台で発散するド変態オナニストアスリート ムラムラが抑えられないボーイッシュアスリート 皆月ひかる','https://jp.netcdn.space/digital/video/1drpt00106a/1drpt00106apl.jpg','2026-05-01','72','524cbe','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('b378c4',3011036303,'CLUB-921','CLUB-921 一流ホテルウーマン上品おま○こ激ピストン中出しレ×プ乱交映像（CLUB-921）','https://jp.netcdn.space/digital/video/club00921/club00921pl.jpg','2026-05-01','119','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('b5c408',3049523299,'AIAS-344','AIAS-344 【AIリマスター版】女体解剖 憂木瞳を暴く','https://jp.netcdn.space/digital/video/149aias00344/149aias00344pl.jpg','2026-05-01','70','1f0ed5','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('b61816',3055031840,'MBRAA-345','MBRAA-345 白星優菜 新人優菜のぬぷっとエステ','https://jp.netcdn.space/digital/video/406mbraa00345/406mbraa00345pl.jpg','2026-05-01','81','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('b9a477',3114563514,'UMD-1006','UMD-1006 男なら一度はやられてみたいっ！！厳選のドスケベ痴女プレイ集ベスト6！！（お姉さん編） Part12','https://jp.netcdn.space/digital/video/125umd01006/125umd01006pl.jpg','2026-05-01','200','b8b2bd','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('bcc552',3167048432,'','BRD-011AI 【AIリマスター版】母子相姦遊戯 憧れの母 里中亜矢子・夜桜すもも','https://jp.netcdn.space/digital/video/brd00011ai/brd00011aipl.jpg','2026-05-01','68','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('c4b7e4',3300385960,'MMRAA-383','MMRAA-383 大久保蓮 18きゅん！','https://jp.netcdn.space/digital/video/406mmraa00383/406mmraa00383pl.jpg','2026-05-01','85','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('c85834',3361223885,'KING-328','KING-328 湘南ビーチで声をかけたビキニギャルが火照った身体をクールダウンさせる冷感ローションマッサージ体験！体温が下がるはずなのに【こっそり混ぜた媚薬】で性欲が覚醒！敏感になった乳首やクリをいじられ、ガニ股失禁イキ潮噴射！快感に負けて自分からデカチン…～まゆみ編～','https://jp.netcdn.space/digital/video/1king00328/1king00328pl.jpg','2026-05-01','75',NULL,NULL,NULL,NULL,NULL,NULL,0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('c928db',3374897981,'AQUCO-180','AQUCO-180 【VR】人気エロ配信者が配信切り忘れで彼氏バレ！？ブチ切れたファンのNTR生配信 渡来ふう','https://jp.netcdn.space/digital/video/aquco00180/aquco00180pl.jpg','2026-05-01','68','397ff9','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('ca05ef',3389386605,'MBRAA-346','MBRAA-346 海老井もえ 恋のバイブレーション！？','https://jp.netcdn.space/digital/video/406mbraa00346/406mbraa00346pl.jpg','2026-05-01','95','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('cd51ce',3444690568,'BMW-357','BMW-357 膣内射精後、抜かずにピストン続行！中出しシェイク状態の妊娠確定セックス53連発 第三弾！','https://jp.netcdn.space/digital/video/bmw00357/bmw00357pl.jpg','2026-05-01','228','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('d38b1c',3549109365,'CAWD-980','CAWD-980 ウエスト52cm 美乳くびれボディ 美しき天才バレリーナ 遂に汚きオヤジまみれポルノ大崩壊大乱交 清野咲','https://jp.netcdn.space/digital/video/cawd00980/cawd00980pl.jpg','2026-05-01','148','45f082','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('d4a318',3567458379,'DOKS-669','DOKS-669 バレたらヤバい状況でクンニされ本気でイッちゃう女たち','https://jp.netcdn.space/digital/video/36doks00669/36doks00669pl.jpg','2026-05-01','114','f05728','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('e3ec98',3823933648,'CAWD-975','CAWD-975 おちょくり上手な幼馴染に学校の至るところでニヤニヤ小悪魔パンチラ誘惑されて… 松岡美桜','https://jp.netcdn.space/digital/video/cawd00975/cawd00975pl.jpg','2026-05-01','126','6f36b3','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('eaa4d1',3936670015,'','DRPT-106B 合宿中の性欲を荷台で発散するド変態オナニストアスリート イキ潮ダダ漏らしスレンダーアスリート 那賀崎ゆきね','https://jp.netcdn.space/digital/video/1drpt00106b/1drpt00106bpl.jpg','2026-05-01','77','524cbe','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('ee666b',3999689507,'AIAV-047','AIAV-047 【最強進化】史上最エロのErodroid降臨！萌えボイスなチビ可愛いAIアイドル 小日向ルナ AVデビュー【フルAI美少女】','https://jp.netcdn.space/digital/video/1aiav00047/1aiav00047pl.jpg','2026-05-01','77','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('ef5a12',4015657721,'','SEN-011AI 【AIリマスター版】ナースしちゃうぞ！！ 桜朱音','https://jp.netcdn.space/digital/video/15sen00011ai/15sen00011aipl.jpg','2026-05-01','114',NULL,NULL,NULL,NULL,NULL,NULL,0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('f3b0ca',4088449722,'DOKS-673','DOKS-673 顔面特化！アヘ顔四つん這い！','https://jp.netcdn.space/digital/video/36doks00673/36doks00673pl.jpg','2026-05-01','136','e1b763','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('f6ac44',4138484915,'BEBL-043','BEBL-043 【VR】ぼくは巨乳メイドのいいなり 松岡奈々','https://jp.netcdn.space/digital/video/bebl00043/bebl00043pl.jpg','2026-05-01','42','','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL),('fd1657',4246099940,'HAME-078','HAME-078 痴〇蟻地獄 伝染⇒増殖する集団獣欲！絶対に逃げられない男たちのテリトリーで汗臭い労働者たちに‘生チ〇ポ慰み’される勤務中女～ヤ〇ルトレディC子編～','https://jp.netcdn.space/digital/video/1hame00078/1hame00078pl.jpg','2026-05-01','38','edb47f','','','','','',0,0,0,0,0,0,0,0,0,NULL,NULL,NULL);
/*!40000 ALTER TABLE `avbook_avmoo_movie` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_avmoo_series`
--

DROP TABLE IF EXISTS `avbook_avmoo_series`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_series` (
  `code_36` varchar(6) NOT NULL,
  `code_10` bigint(20) DEFAULT NULL,
  `series_name` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_series`
--

LOCK TABLES `avbook_avmoo_series` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_series` DISABLE KEYS */;
/*!40000 ALTER TABLE `avbook_avmoo_series` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_avmoo_star`
--

DROP TABLE IF EXISTS `avbook_avmoo_star`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_star` (
  `code_36` varchar(6) NOT NULL,
  `code_10` bigint(20) DEFAULT NULL,
  `star_name` varchar(100) DEFAULT NULL,
  `star_pic` varchar(500) DEFAULT NULL,
  `birthday` varchar(20) DEFAULT NULL,
  `age` varchar(10) DEFAULT NULL,
  `cupsize` varchar(5) DEFAULT NULL,
  `height` varchar(10) DEFAULT NULL,
  `bust` varchar(10) DEFAULT NULL,
  `waist` varchar(10) DEFAULT NULL,
  `hips` varchar(10) DEFAULT NULL,
  `hometown` varchar(100) DEFAULT NULL,
  `hobby` varchar(200) DEFAULT NULL,
  `file_num` int(11) DEFAULT '0',
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_star`
--

LOCK TABLES `avbook_avmoo_star` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_star` DISABLE KEYS */;
INSERT INTO `avbook_avmoo_star` VALUES ('0f5ede',257875662,'優月まりな','https://jp.netcdn.space/mono/actjpgs/yuduki_marina.jpg','','','','','','','','','',0),('109710',278335573,'胡桃さくら','https://jp.netcdn.space/mono/actjpgs/kurumi_sakura.jpg','','','','','','','','','',0),('12251f',304422708,'花狩まい','https://jp.netcdn.space/mono/actjpgs/kagari_mai.jpg','','','','','','','','','',0),('240bd3',604754701,'渚みつき','https://jp.netcdn.space/mono/actjpgs/nagisa_mituki.jpg','','','','','','','','','',0),('26532b',642984904,'波多野結衣','https://jp.netcdn.space/mono/actjpgs/hatano_yui.jpg','','','','','','','','','',0),('2bdb03',735773482,'翔田千里','https://jp.netcdn.space/mono/actjpgs/syouda_tisato.jpg','','','','','','','','','',0),('308c28',814491748,'新井リマ','https://jp.netcdn.space/mono/actjpgs/arai_rima.jpg','','','','','','','','','',0),('363960',909729861,'市井結夏','https://jp.netcdn.space/mono/actjpgs/itii_yuuka.jpg','','','','','','','','','',0),('36ff3f',922697585,'希島あいり','https://jp.netcdn.space/mono/actjpgs/kizima_airi.jpg','','','','','','','','','',0),('4ee054',1323324643,'春菜はな','https://jp.netcdn.space/mono/actjpgs/haruna_hana.jpg','','','','','','','','','',0),('554f0c',1431243930,'斎藤あみり','https://jp.netcdn.space/mono/actjpgs/saitou_amiri.jpg','','','','','','','','','',0),('5d1bb1',1562096050,'弥生みづき','https://jp.netcdn.space/mono/actjpgs/yayoi_miduki.jpg','','','','','','','','','',0),('63d458',1674860693,'紺野ひかる','https://jp.netcdn.space/mono/actjpgs/konno_hikaru.jpg','','','','','','','','','',0),('6adda2',1792909995,'市川りく','https://jp.netcdn.space/mono/actjpgs/itikawa_riku.jpg','','','','','','','','','',0),('7a20ee',2048978539,'通野未帆','https://jp.netcdn.space/mono/actjpgs/toono_miho.jpg','','','','','','','','','',0),('7ec135',2126591282,'柏木こなつ','https://jp.netcdn.space/mono/actjpgs/kasiwagi_konatu.jpg','','','','','','','','','',0),('886fcd',2289028475,'皆月ひかる','https://jp.netcdn.space/mono/actjpgs/minazuki_hikaru.jpg','','','','','','','','','',0),('896c32',2305569313,'加藤結衣','https://jp.netcdn.space/mono/actjpgs/katou_yui.jpg','','','','','','','','','',0),('8b770e',2339835535,'新村あかり','https://jp.netcdn.space/mono/actjpgs/niimura_akari.jpg','','','','','','','','','',0),('92bda7',2461902833,'森沢かな（飯岡かなこ）','https://jp.netcdn.space/mono/actjpgs/iioka_kanako.jpg','','','','','','','','','',0),('93ddb0',2480779309,'有栖舞衣','https://jp.netcdn.space/mono/actjpgs/arisu_mai.jpg','','','','','','','','','',0),('9523a7',2502141824,'佐藤ののか（加藤ももか）','https://jp.netcdn.space/mono/actjpgs/katou_momoka.jpg','','','','','','','','','',0),('96dcea',2531060338,'川上ゆう（森野雫）','https://jp.netcdn.space/mono/actjpgs/kawakami_yuu.jpg','','','','','','','','','',0),('a5f588',2784331777,'小花のん','https://jp.netcdn.space/mono/actjpgs/ohana_non.jpg','','','','','','','','','',0),('b4cd89',3033368862,'藍芽みずき','https://jp.netcdn.space/mono/actjpgs/aiga_mizuki.jpg','','','','','','','','','',0),('b95011',3109032301,'上戸まり','https://jp.netcdn.space/mono/actjpgs/ueto_mari.jpg','','','','','','','','','',0),('bac14b',3133229973,'黒川すみれ','https://jp.netcdn.space/mono/actjpgs/kurokawa_sumire.jpg','','','','','','','','','',0),('bfbf94',3217003587,'希咲那奈','https://jp.netcdn.space/mono/actjpgs/kisaki_nana.jpg','','','','','','','','','',0),('d79dbd',3617439089,'有加里ののか','https://jp.netcdn.space/mono/actjpgs/akari_nonoka.jpg','','','','','','','','','',0),('e4b7ae',3837243006,'明里つむぎ','https://jp.netcdn.space/mono/actjpgs/akari_tumugi.jpg','','','','','','','','','',0),('ec3c21',3963363717,'橘メアリー','https://jp.netcdn.space/mono/actjpgs/tatibana_mearii.jpg','','','','','','','','','',0),('f92b83',4180378417,'松本いちか','https://jp.netcdn.space/mono/actjpgs/matumoto_itika.jpg','','','','','','','','','',0),('ff59d2',4284076754,'美咲かんな','https://jp.netcdn.space/mono/actjpgs/misaki_kanna.jpg','','','','','','','','','',0);
/*!40000 ALTER TABLE `avbook_avmoo_star` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_avmoo_studio`
--

DROP TABLE IF EXISTS `avbook_avmoo_studio`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_avmoo_studio` (
  `code_36` varchar(6) NOT NULL,
  `code_10` bigint(20) DEFAULT NULL,
  `studio_name` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_avmoo_studio`
--

LOCK TABLES `avbook_avmoo_studio` WRITE;
/*!40000 ALTER TABLE `avbook_avmoo_studio` DISABLE KEYS */;
/*!40000 ALTER TABLE `avbook_avmoo_studio` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_crawler_404`
--

DROP TABLE IF EXISTS `avbook_crawler_404`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_crawler_404` (
  `intable_name` varchar(50) NOT NULL,
  `code_36` varchar(6) NOT NULL,
  PRIMARY KEY (`intable_name`,`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_crawler_404`
--

LOCK TABLES `avbook_crawler_404` WRITE;
/*!40000 ALTER TABLE `avbook_crawler_404` DISABLE KEYS */;
INSERT INTO `avbook_crawler_404` VALUES ('avbook_avmoo_movie','1'),('avbook_avmoo_movie','2'),('avbook_avmoo_movie','3');
/*!40000 ALTER TABLE `avbook_crawler_404` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_javbus_magnet`
--

DROP TABLE IF EXISTS `avbook_javbus_magnet`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_javbus_magnet` (
  `magnet_xt` varchar(100) NOT NULL,
  `gid` varchar(20) NOT NULL,
  `magnet_name` varchar(500) DEFAULT NULL,
  `magnet_type` varchar(50) DEFAULT NULL,
  `magnet_date` varchar(30) DEFAULT NULL,
  `have_hd` int(11) DEFAULT '0',
  `have_sub` int(11) DEFAULT '0',
  `download_status` int(11) DEFAULT '0',
  PRIMARY KEY (`magnet_xt`,`gid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_javbus_magnet`
--

LOCK TABLES `avbook_javbus_magnet` WRITE;
/*!40000 ALTER TABLE `avbook_javbus_magnet` DISABLE KEYS */;
INSERT INTO `avbook_javbus_magnet` VALUES ('00E1B64C18019ADBF7544B9A62CE569066355000','68681712239','IPZZ-854','1.83GB','2026-06-04',0,0,0),('023BA8043B2981317E78ECECCEE59E9A43DEA6BA','68681312225','IPZZ-872','3.85GB','2026-06-04',1,0,0),('05569FB7B4167B36A76F8B05DB08550D145F1F8C','68661912255','FWAY-095','3.63GB','2026-06-04',1,0,0),('0A7561AC59D07B6A636E08B59506BB8CE6FB553E','68683912251','DASS-977','4.89GB','2026-06-04',1,0,0),('0B2527793EC776EE726AD30A11E3187739E4A462','68665312272','SNOS-206','1.93GB','2026-06-04',0,0,0),('0CA327DC4B7B70AB6797DCB18DDE9B29CA0C708D','68662412260','JUR-732','5.89GB','2026-06-04',1,0,0),('0CB61ACC0DABFAEF53F7872EF79744A572F14513','68682012247','ipzz-849','7.31GB','2026-06-04',1,0,0),('0E1B99C4E4CDB71461C015E64429B69DD9001EDE','68685012253','AIAV-049','3.26GB','2026-06-01',1,0,0),('0F7E66B3A9EE7264F90B92F9EACC0AFD39EB092F','68681012218','IPZZ-882','4.53GB','2026-06-04',1,0,0),('101104E61AEE2A060E7B0FCA7948B47AF682E669','68680612209','IPZZ-888','4.31GB','2026-06-04',1,0,0),('11CBD9CC8B2E5B7114EC691C49F7C0D95A2F155B','68681012218','ipzz-882','5.83GB','2026-06-04',1,0,0),('128D5476F25D5A29BBF291A1108D38FD6627A6C4','68681712239','IPZZ-854','3.93GB','2026-06-04',1,0,0),('136D35CBAE7A469945F1A804EEEB81ABA394661C','68698012199','ABF-357','5.17GB','2026-06-04',1,0,0),('1F515E14104E20758142CFA70BD7B7CC21146C17','68681612237','ipzz-857','4.76GB','2026-06-04',1,0,0),('22AAD7D0E2202125DF1ACE89000DE1100DC2C469','68681512234','IPZZ-865','1.69GB','2026-06-04',0,0,0),('22D0793B371D6CE3BA9A8D8FB10F1AD91E1AA9CE','68682112249','IPZZ-828','1.97GB','2026-06-04',0,0,0),('245B6C56C2A0F716DD05796CCEB803DAA0D5FB3F','68681412227','IPZZ-869','4.94GB','2026-06-04',1,0,0),('27117E4923BFBDA3F1433B892A792E52256B7BAF','68680612209','IPZZ-888','1.86GB','2026-06-04',0,0,0),('2A3C539224BFC0D993796486D29D13D782028EFB','68662712264','JUR-743-C 祝Madonna専属6周年記念作品 津軽海峡、『不倫』景色。 人目を盗みキスしまくり、1泊2日のガチ二人きりハメ撮り中出し旅行―。','7.70GB','2026-05-28',1,1,0),('2A86D92DEA703BFF830EF2AAA440232ACBB6322D','68681212223','IPZZ-875','1.74GB','2026-06-04',0,0,0),('2E41541D53CCA48F30E25F034BFC48BB63AFC187','68662412260','JUR-732-C 学級委員の僕だけが知る生徒指導・めぐり先生の裏の顔。放課後、学校イチ生真面目な女教師と校内露出に明け暮れていますー。','7.86GB','2026-05-26',1,1,0),('3342D831D739E4C37023F6A439F0F7EDA5975E1D','68698012199','ABF-357','5.19GB','2026-06-04',1,0,0),('3370E850DAE701F163CB3C7EB5CCCAEEA02C67B8','68681212223','IPZZ-875','3.55GB','2026-06-04',1,0,0),('34F188433BE964EB9A7DD7B49597BA58430DAEA5','68682112249','IPZZ-828','4.68GB','2026-06-04',1,0,0),('350E289421AB235E41DE130F165DBD1C6E06CEB0','68681412227','ipzz-869','4.98GB','2026-06-04',1,0,0),('362D1B606E36BA64167499A2C013EDC0E8EEA83B','68681712239','IPZZ-854-C 理性を奪う背徳の課外授業 艶やかな美貌…溢れ出す大人の色気…彼女の姉で担任教師「寧々先生」の誘惑に我を忘れた僕は放課後校内でラブホで何度も彼女を裏切る背徳性交を…。 三澄寧々 生写真3枚セット','7.91GB','2026-05-19',1,1,0),('37146E29B177D2F0411E68B348DDF43C1FDFB923','68662512262','JUR-735','5.31GB','2026-06-04',1,0,0),('3776499BD60CE2867DD5B3215A3250B76DF4CD7B','68681812242','IPZZ-852','2.05GB','2026-06-04',0,0,0),('39102843AEF100E81209AF9A843EB7A391EBCD84','68681412227','IPZZ-869','1.76GB','2026-06-04',0,0,0),('3AA39512E82078184175AC6A31582BA821D47FCE','68680812214','IPZZ-884','1.78GB','2026-06-04',0,0,0),('3B2A85624A2CD7A997D465F6CFD36E02063796D7','68680612209','ipzz-888','4.52GB','2026-06-04',1,0,0),('3C772B3BD9D6D25A1D4607A995DBE1BC44E50C35','68662012258','FWAY-097','3.67GB','2026-06-04',1,0,0),('3E424081EB0CA7EFA881AA2E237C6961C90C2572','68665312272','SNOS-206','4.47GB','2026-06-04',1,0,0),('3F273826AAE59C955DDFB27778AC51406D8524FA','68663512267','JUR-772','5.68GB','2026-06-04',1,0,0),('408ADDEB501B49AC0B983FB548D39CE515FA037E','68680712212','IPZZ-887','8.03GB','2026-06-04',1,0,0),('46E4D6B8407206987486DF2226EB361851ADF279','68680912216','IPZZ-883','1.96GB','2026-06-04',0,0,0),('494C03F4BF7DFA8E35242C257D6730BC7F333D24','68665212269','SNOS-172','6.43GB','2026-06-04',1,0,0),('4DE203AD787E2C50156530BE0609EE9983D4752B','68681112221','ipzz-881','5.61GB','2026-06-04',1,0,0),('4EF5D41ED24D6F7A64B7055F9C1E34BD7793455B','68681912244','ipzz-850','4.99GB','2026-06-04',1,0,0),('4FB3B0C5B54E5455D1D008EC1C11DFAA9E3044BA','68698112201','ABF-351','4.67GB','2026-06-04',1,0,0),('50f771941555396dac90fd629a474082c21ec645','68590478643','YMDS-290','6.73GB','2026-06-03',1,0,0),('515F4936161883D01F54EAF5BB15C617B4F1B4BC','68698112201','ABF-351','4.64GB','2026-06-03',1,0,0),('54232F786B2FF508CA78ABBBCBE050B17173FFCC','68681912244','IPZZ-850','4.96GB','2026-06-04',1,0,0),('5C276DB3579C99B32FABB417B08188A0E8D77031','68681612237','IPZZ-857','1.77GB','2026-06-04',0,0,0),('5D2D1C530B9D472563BAAC6B4ABEAD2C4F295811','68683912251','DASS-977-C 【チツハラ復讐】恨まれた生徒にじわじわ子宮を汚される彩月先生。肉厚おま○こ陰湿イカセ計画。 彩月七緒','7.74GB','2026-05-21',1,1,0),('5F2537EE9FCF7D2EB3ECD9D7FC393EC7F341E685','68681112221','IPZZ-881','5.57GB','2026-06-04',1,0,0),('5F470467567B076AC5E18B4D04D05EA8B278590F','68703212204','EUUD-88','3.90GB','2026-06-04',1,0,0),('5F97B366BB42FB6BD284B529B2CD7D9B808F11FF','68681512234','ipzz-865','4.42GB','2026-06-04',1,0,0),('64570110E05BB0B074F1A02243F94500B72B3CE6','68681812242','IPZZ-852','5.38GB','2026-06-04',1,0,0),('6C51261F59DC1BCF790A02DF9196AFAD3F194A4F','68661912255','fway-095','4.70GB','2026-06-04',1,0,0),('7E862180C8E29B9244833B7C1CD9ECA66ED4B0CD','68682012247','IPZZ-849','5.67GB','2026-06-04',1,0,0),('7F6217274321EE6BE7761BFA0A8F93B634397F21','68662012258','fway-097','4.77GB','2026-06-04',1,0,0),('802ECD16B4DE23E226778349736B71165C7A1AA5','68698012199','abf-357','5.21GB','2026-06-03',1,0,0),('80D2412708C29D345E7181B96E31790CD27FEC67','68681012218','IPZZ-882','1.99GB','2026-06-04',0,0,0),('815DFF5C1832D8D95D0916889D2F257855188091','68682012247','IPZZ-849','2.56GB','2026-06-04',0,0,0),('81F409D1A47E21ACB29590767A448E87193948BB','68685012253','AIAV-049','746.72MB','2026-06-01',0,0,0),('8B06EE8B898161BF7BC1A3C3E04D6C229F603EBD','68680812214','IPZZ-884','4.81GB','2026-06-04',1,0,0),('8C7463C473797F466346488352F963507F9D943C','68681612237','IPZZ-857','4.72GB','2026-06-04',1,0,0),('8DE30AD03C2F7E4A1337730FBC4BB2C5CAFB5F36','68663512267','JUR-772-C 快楽フルコースに依存して≪鬼リピート！！≫ 妻の親友・那美さんにイキ狂わされる∞搾精エステサロン','7.86GB','2026-05-26',1,1,0),('96EFC1CAB0D562EE114992389DD65454F51DA2C5','68665212269','SNOS-172','2.84GB','2026-06-04',0,0,0),('97BF6723173A8EF381F3F3B4618F20A8188D75B0','68698012199','ABF-357','1.38GB','2026-06-04',0,0,0),('97F476AD19BF0C1D4841F52EFA88040B3E124AAB','68680912216','ipzz-883','5.35GB','2026-06-04',1,0,0),('983B81DE11B8C952D24B031206A39BE8C5D4ABA4','68662712264','JUR-743','7.46GB','2026-06-04',1,0,0),('98497FA98F87B220FE3224F0CDC8929B57AA1C8F','68665212269','snos-172','8.21GB','2026-06-04',1,0,0),('A9D2045B2D762B1A1AE57C1F7B12FCC2CF04B2F1','68681112221','IPZZ-881','1.76GB','2026-06-04',0,0,0),('ACEE8D937CA63C6899E5F5A516319112C38132D7','68681712239','ipzz-854','5.01GB','2026-06-04',1,0,0),('AE0A4A672AECA7210A13B4880AA862C3778A4C83','68698112201','ABF-351','1.26GB','2026-06-04',0,0,0),('B2015CD31C264414D6A03A2D251D819A5040CF7A','68681212223','ipzz-875','4.67GB','2026-06-04',1,0,0),('BE47EEA880DFA8A0003DFC0BB3FFA7AC45D32B2D','68681812242','ipzz-852','5.42GB','2026-06-04',1,0,0),('C0BC3E6B1B1F2C955C81CE3B138AB10F347571C9','68677212206','ROYD-327','4.61GB','2026-06-04',1,0,0),('C4EDF843747FB03725AE16384E8643992409855A','68698112201','ABF-351','4.65GB','2026-06-04',1,0,0),('C65B3303F8E76E9950A7D9664E48F353C8962D57','68681312225','ipzz-872','5.08GB','2026-06-04',1,0,0),('C7355EF713E35C6C1D87B02ACE0D94760A96FAE1','68677212206','ROYD-327-C 無防備に黒パンストを見せつける姉ちゃんのデカ尻を揉み倒して中出ししてしまった僕。','7.79GB','2026-05-23',1,1,0),('c862cfd38e18a63e4630b38c0676b92e0230b881','68591178665','YMDS-283','1.33GB','2026-06-03',0,0,0),('CDC419AE090B99A82C8B35D8E85B5417F3C00B74','68662512262','JUR-735-C 「義母さん、子供が欲しいんでしょ？」 淡白な夫の単身赴任中、私は性欲旺盛な連れ子の真一君に種付け中出しされ続けました…。','7.79GB','2026-05-29',1,1,0),('ceba9e43425c5a2edf800f63ae5e21ff913bf5ef','68590478643','YMDS-290','1.63GB','2026-06-03',0,0,0),('D1709C932E03D0D43BA66D55A0923F784A7E3ABD','68698112201','abf-351','4.68GB','2026-06-03',1,0,0),('d230fdf65745cb60d4dd503944bd58f0572bff78','68590578646','YMDS-289','6.36GB','2026-06-03',1,0,0),('D267C92A3D9924218E48889EA9834E53047EE69A','68682112249','ipzz-828','5.89GB','2026-06-04',1,0,0),('d2dfe957706374005c9e8afe1778c55f8c98b459','68590578646','YMDS-289','1.54GB','2026-06-04',0,0,0),('DA40CDC77824F7A5F43AA132AF065984912D54C3','68662512262','JUR-735','5.32GB','2026-06-04',1,0,0),('DBF30A3E615A5CC9AEC544BB20853A38924E5213','68665312272','snos-206','5.73GB','2026-06-04',1,0,0),('DE49CE22FAB420BEB89F80F4930990FD59ACB58E','68698012199','ABF-357','5.17GB','2026-06-03',1,0,0),('DF0790F23063BCF2BD8EE857B15F138E166C5424','68681512234','IPZZ-865','4.39GB','2026-06-04',1,0,0),('E4A20F952E38C36DC1D34C7E86B743296BF14363','68681312225','IPZZ-872','1.78GB','2026-06-04',0,0,0),('E5978EA57CAB958F8CACDA92B525287C0741773D','68681912244','IPZZ-850-C ニートのボクを心配した幼なじみの「もも」が社会復帰を賭けTTM（勃ったら負け）ゲームを提案！ドスケベBODYを駆使した過激過ぎるエロ誘惑に秒殺フル勃起のフルボッコ射精させられたボク。 桜空もも 生写真3枚セット','7.83GB','2026-05-21',1,1,0),('E7987893EF0E6FEE5B13D0CEB824354B2BC5B13B','68681412227','IPZZ-869-C 身代わり肉便器 射精しても射精しても終わらない絶倫極道オヤジとの10日間監禁生活 生写真3枚セット','7.74GB','2026-06-02',1,1,0),('e7e70e732d512f582577ce9e0fecc501685a25f4','68591178665','YMDS-283','5.36GB','2026-06-04',1,0,0),('EEEB659662ECC5446CE0A5583A27161C8ADACEF1','68680712212','IPZZ-887','2.41GB','2026-06-04',0,0,0),('EF6C5BF8B9B6D38219A21CA10DDADAD158128005','68680712212','ipzz-887','8.07GB','2026-06-04',1,0,0),('F17BEC1C2FB7207B8CB7B7162EC95A853A9D62A8','68680812214','ipzz-884','4.84GB','2026-06-04',1,0,0),('F2F679BE9F6E053F77FB5AE9FD579D45D6F86D53','68703212204','euud-88','3.94GB','2026-06-03',1,0,0),('F5B822384D776CD36203313E3E6798380B66481F','68683912251','DASS-977','4.89GB','2026-06-04',1,0,0),('FCC2F6E0A87AFFD7536AD6A32183DB2198D5B2DE','68680912216','IPZZ-883','5.31GB','2026-06-04',1,0,0);
/*!40000 ALTER TABLE `avbook_javbus_magnet` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_javbus_movie`
--

DROP TABLE IF EXISTS `avbook_javbus_movie`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_javbus_movie` (
  `censored_id` varchar(20) NOT NULL,
  `gid` varchar(20) DEFAULT NULL,
  `movie_title` varchar(500) DEFAULT NULL,
  `movie_pic_cover` varchar(500) DEFAULT NULL,
  `release_date` varchar(20) DEFAULT NULL,
  `movie_length` varchar(10) DEFAULT NULL,
  `Director` varchar(100) DEFAULT NULL,
  `Studio` varchar(100) DEFAULT NULL,
  `Label` varchar(100) DEFAULT NULL,
  `Series` varchar(100) DEFAULT NULL,
  `avmoo_code_36` varchar(6) DEFAULT NULL,
  `Similar` text,
  PRIMARY KEY (`censored_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_javbus_movie`
--

LOCK TABLES `avbook_javbus_movie` WRITE;
/*!40000 ALTER TABLE `avbook_javbus_movie` DISABLE KEYS */;
INSERT INTO `avbook_javbus_movie` VALUES ('ABF-351','68698112201','ABF-351 新人女子アナ 『性』いっぱい頑張りますっ…！！ 河合あすな',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('ABF-357','68698012199','ABF-357 男だらけのラーメン屋に三佳 詩、置いてきた。 三佳詩【限定特典映像10分付き】',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('AIAV-049','68685012253','AIAV-049 【最強進化】騎乗位大好き！萌えボイスAIアイドル 小日向ルナがアナタを見つめて痴女責めフルスロットル【フルAI美少女】',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('DASS-977','68683912251','DASS-977 【チツハラ復讐】恨まれた生徒にじわじわ子宮を汚される彩月先生。肉厚おま○こ陰湿イカセ計画。 彩月七緒',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('DPHN-170','','DPHN-170 非日常的悶絶遊戯 撮影会のバイトを始める元レースクイーンの奥様、葵の場合',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('EUUD-88','68703212204','EUUD-88 敏感熟ボディ痙攣絶頂!!大量失禁&放尿&イキ潮&ハメ潮オルガズム超セックス',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('FWAY-095','68661912255','FWAY-095 みんな、おっぱいが好き 紫堂るい',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('FWAY-097','68662012258','FWAY-097 ミルキードール 奥井千晴',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-828','68682112249','IPZZ-828 露出水着で晒された水泳部顧問の肉感健康的ボディ 教師と生徒にはめられザーメンまみれの真夏の輪●合宿 長浜みつり',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-849','68682012247','IPZZ-849 FIRST IMPRESSION 192 ほんわか癒し系だけど頼れる上司のオトナっぽ可愛い丸の内OL AVデビュー 篠崎沙帆',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-850','68681912244','IPZZ-850 ニートのボクを心配した幼なじみの「もも」が社会復帰を賭けTTM（勃ったら負け）ゲームを提案！ドスケベBODYを駆使した過激過ぎるエロ誘惑に秒殺フル勃起のフルボッコ射精させられたボク。 桜空もも',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-852','68681812242','IPZZ-852 死ぬほど嫌いな義父の大好物は女子○生のワタシでした…犯●れながらイカされる最大屈辱レ×プ 堀北桃愛',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-854','68681712239','IPZZ-854 理性を奪う背徳の課外授業 艶やかな美貌…溢れ出す大人の色気…彼女の姉で担任教師「寧々先生」の誘惑に我を忘れた僕は放課後校内でラブホで何度も彼女を裏切る背徳性交を…。 三澄寧々',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-857','68681612237','IPZZ-857 突然の豪雨で小動物みたいな女後輩宅へお泊まり 酔って距離感近くなり可愛すぎる顔と隙だらけの部屋着姿に彼女持ちの俺、我慢の限界… 山田鈴奈',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-865','68681512234','IPZZ-865 【罵倒淫語×大量顔射×完全主観】 ドMなボクを笑顔で蔑んでくれる毒舌ドS美少女メイドの罵倒ご奉仕 さくらわかな',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-869','68681412227','IPZZ-869 身代わり肉便器 射精しても射精しても終わらない絶倫極道オヤジとの10日間監禁生活 藤咲まい',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-872','68681312225','IPZZ-872 アイドル並みに可愛いオタク友達と推しライブ後、集中豪雨直撃で急遽ホテル相部屋に童貞からかうお遊び誘惑を真に受けたボクは朝までびしょ濡れ絶倫性交 辻みいな',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-875','68681212223','IPZZ-875 妻の浮気を知り女性不信になった俺は息子を世話するおっとり癒し系保育士さんに誘われホテル密会…見た目からは想像もつかない淫らな腰使いに何度も射精してしまった… 花咲澪',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-881','68681112221','IPZZ-881 押し弱真面目JDと二人きりになったおじさん寮長が性欲我慢できずに襲ったら雑魚マ○コすぎて元旦まで貪り続けた大晦日 愛才りあ',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-882','68681012218','IPZZ-882 電車内で痴●されてもイカされてもお漏らししても声を我慢することしかできない’やめて’が言えない制服美少女 林芽依',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-883','68680912216','IPZZ-883 パワハラもセクハラもNOと言わない従順すぎる社長秘書にライン超えのエロ命令を続けたらスケベMペットに調教完了 安西澪',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-884','68680812214','IPZZ-884 泥●して目を覚ましたら隣に不仲な同僚女子社員が！？シラフで改めて「おかわりSEX」したら会社を休むレベルでお互いのセックスの相性が神過ぎた件 西宮ゆめ',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-887','68680712212','IPZZ-887 小柄で物静かな美少女が溺れた媚薬前戯と喘ぐ暇すら与えない対面ベロキス痴● 瀬緒凛',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('IPZZ-888','68680612209','IPZZ-888 僕の担当ナースは隠れ巨乳だし人を疑うことを知らないのでいつでもヤリ放題いいなり性処理ナースとしてご奉仕してもらってます 坂井美桜',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('JUR-732','68662412260','JUR-732 学級委員の僕だけが知る生徒指導・めぐり先生の裏の顔。放課後、学校イチ生真面目な女教師と校内露出に明け暮れていますー。',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('JUR-735','68662512262','JUR-735 「義母さん、子供が欲しいんでしょ？」 淡白な夫の単身赴任中、私は性欲旺盛な連れ子の真一君に種付け中出しされ続けました…。 新妻ゆうか',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('JUR-743','68662712264','JUR-743 祝Madonna専属6周年記念作品 津軽海峡、『不倫』景色。 人目を盗みキスしまくり、1泊2日のガチ二人きりハメ撮り中出し旅行―。 木下凛々子',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('JUR-772','68663512267','JUR-772 快楽フルコースに依存して≪鬼リピート！！≫ 妻の親友・那美さんにイキ狂わされる∞搾精エステサロン 沖宮那美',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('MFCS-210','','MFCS-210 なぎさ',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('ROYD-327','68677212206','ROYD-327 無防備に黒パンストを見せつける姉ちゃんのデカ尻を揉み倒して中出ししてしまった僕。 鳳みゆ',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('SGKI-090','','SGKI-090 わいせつ行為対策護身術「感じてる顔を見せてはいけません」2 感じてると暴漢をつけあがらせる！何をされても無反応',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('SNOS-172','68665212269','SNOS-172 新世代グラドル生々しく嘘のないリアル4セックス 博多彩葉',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('SNOS-206','68665312272','SNOS-206 あの親近感あって、肉感溢れるスタイルの超庶民的お姉さんの、アダルトエロス解禁― ガチンコ肉感大覚醒。 鈴木希',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('YMDS-283','68591178665','YMDS-283 ヤリマンワゴンが行く！！ハプニング ア ゴーゴー！！宍戸里帆とリズの珍道中 制御不能！たかぶるムラムラゲージで超加速シロウト逆ナンオンパレード 露出アンブロック編',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('YMDS-289','68590578646','YMDS-289 裏風俗学園祭 エロかわ巨乳女子○生の密着ご奉仕ソーププレイ 糸井瑠花',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL),('YMDS-290','68590478643','YMDS-290 裏風俗学園祭 エロかわ巨乳女子○生の密着ご奉仕ソーププレイ 桜ゆの',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL);
/*!40000 ALTER TABLE `avbook_javbus_movie` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `avbook_javlib_movie`
--

DROP TABLE IF EXISTS `avbook_javlib_movie`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `avbook_javlib_movie` (
  `code_36` varchar(20) NOT NULL,
  `censored_id` varchar(20) DEFAULT NULL,
  `movie_title` varchar(500) DEFAULT NULL,
  `movie_pic_cover` varchar(500) DEFAULT NULL,
  `score` varchar(10) DEFAULT NULL,
  `userswanted` int(11) DEFAULT '0',
  `userswatched` int(11) DEFAULT '0',
  `usersowned` int(11) DEFAULT '0',
  `comments` int(11) DEFAULT '0',
  PRIMARY KEY (`code_36`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `avbook_javlib_movie`
--

LOCK TABLES `avbook_javlib_movie` WRITE;
/*!40000 ALTER TABLE `avbook_javlib_movie` DISABLE KEYS */;
INSERT INTO `avbook_javlib_movie` VALUES ('javme3qq44','SAVR-01078','SAVR-01078 【VR】婚約後、ろくに抱かれてない若妻の抜かずの逆流2連射テクに何度も悶絶する濃厚ママ活 碧那美海','','',0,0,0,0),('javme3qq4q','VRKM-01827','VRKM-01827 【VR】乙アリスに沼る','','',0,0,0,0),('javme3qq4u','SIVR-485','SIVR-485 【VR】VR NO.1 STYLE 鈴木希 解禁 親近感ある笑顔と、着衣おっぱいーー あの話題の超庶民お姉ちゃんのスケベが爆発しちゃうイチャイチャ同棲生活 鈴木希','','',0,0,0,0),('javme3qq4y','MDVR-446','MDVR-446 【VR】初8KMOODYZVRBEST1116分-18時間超-','','',0,0,0,0),('javmef','','','','',0,0,0,0),('javmefl7su','SAVR-01077','SAVR-01077 【VR】超絶おっぱい空間 ハーレムパコパコなまSEX 桜ゆの 胡桃さくら 宮西ひかる','','',0,0,0,0);
/*!40000 ALTER TABLE `avbook_javlib_movie` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-06-06  3:25:18
