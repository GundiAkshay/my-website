-- WebSentinel lab dump (synthetic data only)
-- MySQL dump 10.13  Distrib 8.0.36

CREATE TABLE `customers` (
  `id` int NOT NULL AUTO_INCREMENT,
  `email` varchar(255) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  PRIMARY KEY (`id`)
);

INSERT INTO `customers` VALUES
  (1,'fixture@example.invalid','$2y$10$labonlynotarealhash000000000000000000000000000'),
  (2,'second@example.invalid','$2y$10$labonlynotarealhash111111111111111111111111111');
