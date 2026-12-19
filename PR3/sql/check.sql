SELECT table_name,column_name,data_type FROM information_schema.columns
WHERE table_schema='raw' AND column_name IN ('minutes','expires','percent','nickname','label')
ORDER BY table_name;
