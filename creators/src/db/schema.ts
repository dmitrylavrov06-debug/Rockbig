import {text, integer, sqliteTable} from 'drizzle-orm/sqlite-core'
export const authors = sqliteTable('authors', {
 id:text('id').primaryKey(), username:text('username').notNull(), channel:text('channel').notNull(), 
 status:text('status').notNull().default('review'), created:integer('created').notNull(), 
})
export const clips = sqliteTable('clips', {
 id:text('id').primaryKey(), author:text('author').notNull().references(()=>authors.id), url:text('url').unique().notNull(),
 claimed:integer('claimed').notNull(), verified:integer('verified'), cents:integer('cents'), 
 status:text('status').notNull().default('review'), created:integer('created').notNull()
})
export const payouts = sqliteTable('payouts',{
 id:text('id').primaryKey(),author:text('author').notNull().references(()=>authors.id),
 wallet:text('wallet'),state:text('state').notNull().default('pending'),tx:text('tx').unique(),resolved:integer('resolved'),blocks:integer('blocks').notNull(), cents:integer('cents').notNull(), created:integer('created').notNull()
})
export const profiles=sqliteTable('profiles',{
 id:text('id').primaryKey(), nickname:text('nickname').notNull(), avatar:text('avatar').notNull(), country:text('country').notNull(), extra:text('extra').notNull(), third:text('third').notNull().default(''), seen:integer('seen').default(0).notNull()
})
export const security=sqliteTable('security',{
 id:text('id').primaryKey(),wallet:text('wallet').notNull(),hash:text('hash').notNull(),salt:text('salt').notNull(),attempts:integer('attempts').default(0).notNull(),until:integer('until').default(0).notNull()
})
export const history=sqliteTable('history',{
 id:text('id').primaryKey(), author:text('author').notNull(),clip:text('clip').notNull(),delta:integer('delta').notNull(),created:integer('created').notNull()
})
export const messages=sqliteTable('messages',{
 id:text('id').primaryKey(),author:text('author').notNull(),thread:text('thread').notNull(),owner:integer('owner').notNull(),body:text('body').notNull(),created:integer('created').notNull(),closed:integer('closed').notNull().default(0)
})
export const regions=sqliteTable('regions',{
 country:text('country').primaryKey(),status:text('status').notNull()
})
export const tokens=sqliteTable('social_tokens',{
 id:text('id').primaryKey(),state:text('state'),deadline:integer('deadline'),cipher:text('cipher')
})
export const counters=sqliteTable('counters',{
 clip:text('clip').primaryKey(),count:integer('count').notNull(),updated:integer('updated').notNull()
})
