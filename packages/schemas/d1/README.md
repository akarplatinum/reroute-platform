# D1 Database Schema & Migrations

## Migration Workflow

1. Create new migration:
   ```bash
   wrangler d1 migrations create cerebro-os add_new_field
   ```

2. Edit migration file:
   ```bash
   vim packages/schemas/d1/migrations/0004_add_new_field.sql
   ```

3. Test locally:
   ```bash
   wrangler d1 migrations apply cerebro-os --local
   ```

4. Deploy to production:
   ```bash
   wrangler d1 migrations apply cerebro-os --remote
   ```

5. Sync TypeScript types:
   ```bash
   pnpm sync-types
   ```
