CREATE TABLE `counters` (
	`clip` text PRIMARY KEY NOT NULL,
	`count` integer NOT NULL,
	`updated` integer NOT NULL
);
--> statement-breakpoint
CREATE TABLE `history` (
	`id` text PRIMARY KEY NOT NULL,
	`author` text NOT NULL,
	`clip` text NOT NULL,
	`delta` integer NOT NULL,
	`created` integer NOT NULL
);
--> statement-breakpoint
CREATE TABLE `messages` (
	`id` text PRIMARY KEY NOT NULL,
	`author` text NOT NULL,
	`thread` text NOT NULL,
	`owner` integer NOT NULL,
	`body` text NOT NULL,
	`created` integer NOT NULL,
	`closed` integer DEFAULT 0 NOT NULL
);
--> statement-breakpoint
CREATE TABLE `profiles` (
	`id` text PRIMARY KEY NOT NULL,
	`nickname` text NOT NULL,
	`avatar` text NOT NULL,
	`country` text NOT NULL,
	`extra` text NOT NULL,
	`seen` integer DEFAULT 0 NOT NULL
);
--> statement-breakpoint
CREATE TABLE `regions` (
	`country` text PRIMARY KEY NOT NULL,
	`status` text NOT NULL
);
--> statement-breakpoint
CREATE TABLE `security` (
	`id` text PRIMARY KEY NOT NULL,
	`wallet` text NOT NULL,
	`hash` text NOT NULL,
	`salt` text NOT NULL,
	`attempts` integer DEFAULT 0 NOT NULL,
	`until` integer DEFAULT 0 NOT NULL
);
--> statement-breakpoint
CREATE TABLE `social_tokens` (
	`id` text PRIMARY KEY NOT NULL,
	`state` text,
	`deadline` integer,
	`cipher` text
);
