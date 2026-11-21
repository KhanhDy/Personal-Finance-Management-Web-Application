-- =============================================================================
-- BTL Python - Quan ly chi tieu ca nhan
-- Schema MySQL 8.0+ (InnoDB, utf8mb4)
--
-- Cach dung:
--   A) Tao CSDL bang tay (file nay):
--        mysql -u root -p < sql/schema_mysql.sql
--      File da tao bang + ghi nhan revision Alembic 9c1f4d2b7a10,
--      vi vay KHONG chay `flask db upgrade` sau do.
--
--   B) De Flask-Migrate quan ly schema:
--        Chi chay PHAN 1 (tao database) ben duoi, sau do:
--        .\.venv\Scripts\python.exe -m flask db upgrade
--      Khong chay PHAN 2 va PHAN 3.
--
-- Luu y: file dung CREATE TABLE IF NOT EXISTS, khong xoa du lieu cu.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- PHAN 1: Tao database (luon chay)
-- ---------------------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS `personal_finance`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE `personal_finance`;

-- Tuy chon: tao user rieng cho ung dung thay vi dung root.
-- CREATE USER IF NOT EXISTS 'expense_app'@'localhost' IDENTIFIED BY 'doi-mat-khau-manh';
-- GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
--   ON `personal_finance`.* TO 'expense_app'@'localhost';
-- FLUSH PRIVILEGES;

-- ---------------------------------------------------------------------------
-- PHAN 2: Bang nghiep vu (chi chay khi dung cach A)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `users` (
  `id`            INT             NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(50)     NOT NULL,
  `email`         VARCHAR(120)    NOT NULL,
  `password_hash` VARCHAR(255)    NOT NULL,
  `currency`      VARCHAR(3)      NOT NULL,
  `is_active`     TINYINT(1)      NOT NULL,
  `created_at`    DATETIME        NOT NULL,
  `updated_at`    DATETIME        NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_users_username` (`username`),
  UNIQUE KEY `ix_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `categories` (
  `id`         INT          NOT NULL AUTO_INCREMENT,
  `user_id`    INT          NULL,            -- NULL = danh muc mac dinh dung chung
  `name`       VARCHAR(50)  NOT NULL,
  `type`       VARCHAR(7)   NOT NULL,
  `icon`       VARCHAR(30)  NOT NULL,
  `color`      VARCHAR(7)   NOT NULL,
  `created_at` DATETIME     NOT NULL,
  `updated_at` DATETIME     NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `uq_category_user_name_type` UNIQUE (`user_id`, `name`, `type`),
  CONSTRAINT `ck_category_type` CHECK (`type` IN ('income', 'expense')),
  CONSTRAINT `fk_categories_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `budgets` (
  `id`           INT            NOT NULL AUTO_INCREMENT,
  `user_id`      INT            NOT NULL,
  `category_id`  INT            NULL,        -- NULL = ngan sach tong cua thang
  `period`       VARCHAR(7)     NOT NULL,    -- 'YYYY-MM'
  `amount_limit` DECIMAL(14,2)  NOT NULL,
  `created_at`   DATETIME       NOT NULL,
  `updated_at`   DATETIME       NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `uq_budget_user_category_period`
    UNIQUE (`user_id`, `category_id`, `period`),
  CONSTRAINT `ck_budget_amount_positive` CHECK (`amount_limit` > 0),
  CONSTRAINT `fk_budgets_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_budgets_category` FOREIGN KEY (`category_id`)
    REFERENCES `categories` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `transactions` (
  `id`             INT            NOT NULL AUTO_INCREMENT,
  `user_id`        INT            NOT NULL,
  `category_id`    INT            NOT NULL,
  `type`           VARCHAR(7)     NOT NULL,
  `amount`         DECIMAL(14,2)  NOT NULL,
  `note`           VARCHAR(255)   NULL,
  `occurred_at`    DATE           NOT NULL,
  `payment_method` VARCHAR(20)    NOT NULL,
  `created_at`     DATETIME       NOT NULL,
  `updated_at`     DATETIME       NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_transaction_user_occurred` (`user_id`, `occurred_at`),
  KEY `ix_transaction_user_category` (`user_id`, `category_id`),
  KEY `ix_transactions_occurred_at` (`occurred_at`),
  CONSTRAINT `ck_transaction_type` CHECK (`type` IN ('income', 'expense')),
  CONSTRAINT `ck_transaction_amount_positive` CHECK (`amount` > 0),
  CONSTRAINT `ck_transaction_payment_method`
    CHECK (`payment_method` IN ('cash', 'bank', 'card', 'ewallet')),
  CONSTRAINT `fk_transactions_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_transactions_category` FOREIGN KEY (`category_id`)
    REFERENCES `categories` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `recurring_transactions` (
  `id`             INT            NOT NULL AUTO_INCREMENT,
  `user_id`        INT            NOT NULL,
  `category_id`    INT            NOT NULL,
  `type`           VARCHAR(7)     NOT NULL,
  `amount`         DECIMAL(14,2)  NOT NULL,
  `note`           VARCHAR(255)   NULL,
  `payment_method` VARCHAR(20)    NOT NULL,
  `day_of_month`   INT            NOT NULL,
  `start_date`     DATE           NOT NULL,
  `end_date`       DATE           NULL,
  `last_run`       DATE           NULL,
  `is_active`      TINYINT(1)     NOT NULL,
  `created_at`     DATETIME       NOT NULL,
  `updated_at`     DATETIME       NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_recurring_user_active` (`user_id`, `is_active`),
  CONSTRAINT `ck_recurring_type` CHECK (`type` IN ('income', 'expense')),
  CONSTRAINT `ck_recurring_amount_positive` CHECK (`amount` > 0),
  CONSTRAINT `ck_recurring_payment_method`
    CHECK (`payment_method` IN ('cash', 'bank', 'card', 'ewallet')),
  CONSTRAINT `ck_recurring_day_of_month` CHECK (`day_of_month` BETWEEN 1 AND 28),
  CONSTRAINT `fk_recurring_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_recurring_category` FOREIGN KEY (`category_id`)
    REFERENCES `categories` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- PHAN 3: Ghi nhan Alembic da o revision hien tai (chi chay khi dung cach A)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `alembic_version` (
  `version_num` VARCHAR(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DELETE FROM `alembic_version`;
INSERT INTO `alembic_version` (`version_num`) VALUES ('9c1f4d2b7a10');

-- ---------------------------------------------------------------------------
-- Kiem tra nhanh
-- ---------------------------------------------------------------------------
SHOW TABLES;
SELECT * FROM `alembic_version`;
