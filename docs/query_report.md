# Query Count Report

View: list of 100 documents, reading author, category, and tags.

| Implementation | Query Count | Time (ms) |
|---|---|---|
| Without optimization | 301 | 186.1 |
| With optimization | 2 | 9.2 |

## SQL of the optimized version

**Query 1**

```sql
SELECT "documents_document"."id", "documents_document"."title", "documents_document"."slug", "documents_document"."body", "documents_document"."author_id", "documents_document"."category_id", "documents_document"."is_published", "documents_document"."views", "documents_document"."created_at", "documents_document"."updated_at", "auth_user"."id", "auth_user"."password", "auth_user"."last_login", "auth_user"."is_superuser", "auth_user"."username", "auth_user"."first_name", "auth_user"."last_name", "auth_user"."email", "auth_user"."is_staff", "auth_user"."is_active", "auth_user"."date_joined", "documents_category"."id", "documents_category"."name", "documents_category"."description", "documents_category"."created_at" FROM "documents_document" INNER JOIN "auth_user" ON ("documents_document"."author_id" = "auth_user"."id") LEFT OUTER JOIN "documents_category" ON ("documents_document"."category_id" = "documents_category"."id") ORDER BY "documents_document"."created_at" DESC LIMIT 100
```

**Query 2**

```sql
SELECT ("documents_document_tags"."document_id") AS "_prefetch_related_val_document_id", "documents_tag"."id", "documents_tag"."name" FROM "documents_tag" INNER JOIN "documents_document_tags" ON ("documents_tag"."id" = "documents_document_tags"."tag_id") WHERE "documents_document_tags"."document_id" IN (5001, 5000, 4999, 4998, 4997, 4996, 4995, 4994, 4993, 4992, 4991, 4990, 4989, 4988, 4987, 4986, 4985, 4984, 4983, 4982, 4981, 4980, 4979, 4978, 4977, 4976, 4975, 4974, 4973, 4972, 4971, 4970, 4969, 4968, 4967, 4966, 4965, 4964, 4963, 4962, 4961, 4960, 4959, 4958, 4957, 4956, 4955, 4954, 4953, 4952, 4951, 4950, 4949, 4948, 4947, 4946, 4945, 4944, 4943, 4942, 4941, 4940, 4939, 4938, 4937, 4936, 4935, 4934, 4933, 4932, 4931, 4930, 4929, 4928, 4927, 4926, 4925, 4924, 4923, 4922, 4921, 4920, 4919, 4918, 4917, 4916, 4915, 4914, 4913, 4912, 4911, 4910, 4909, 4908, 4907, 4906, 4905, 4904, 4903, 4902) ORDER BY "documents_tag"."name" ASC
```
