CREATE TABLE `authors` (
	`id` text PRIMARY KEY NOT NULL,
	`username` text NOT NULL,
	`channel` text NOT NULL,
	`status` text DEFAULT 'review' NOT NULL,
	`created` integer NOT NULL
);
--> statement-breakpoint
CREATE TABLE `clips` (
	`id` text PRIMARY KEY NOT NULL,
	`author` text NOT NULL,
	`url` text NOT NULL,
	`claimed` integer NOT NULL,
	`verified` integer,
	`cents` integer,
	`status` text DEFAULT 'review' NOT NULL,
	`created` integer NOT NULL,
	FOREIGN KEY (`author`) REFERENCES `authors`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE UNIQUE INDEX `clips_url_unique` ON `clips` (`url`);