CREATE TABLE `payouts` (
	`id` text PRIMARY KEY NOT NULL,
	`author` text NOT NULL,
	`blocks` integer NOT NULL,
	`cents` integer NOT NULL,
	`created` integer NOT NULL,
	FOREIGN KEY (`author`) REFERENCES `authors`(`id`) ON UPDATE no action ON DELETE no action
);
