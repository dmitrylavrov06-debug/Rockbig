ALTER TABLE `payouts` ADD `wallet` text;--> statement-breakpoint
ALTER TABLE `payouts` ADD `state` text DEFAULT 'pending' NOT NULL;--> statement-breakpoint
ALTER TABLE `payouts` ADD `tx` text;--> statement-breakpoint
ALTER TABLE `payouts` ADD `resolved` integer;--> statement-breakpoint
CREATE UNIQUE INDEX `payouts_tx_unique` ON `payouts` (`tx`);