PS D:\Engineering Masala\Sem 7\RasaCare\Dev> $env:PYTHONPATH = "D:\Engineering Masala\Sem 7\RasaCare\Dev"
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> python backend/kg/v2/KG_V2_REBUILD_PIPELINE.py full `
>>   --neo4j-uri bolt://localhost:7687 `
>>   --neo4j-user neo4j `
>>   --neo4j-password rasacare
>> 
WARNING:neo4j.notifications:Received notification from DBMS server: <GqlStatusObject gql_status='01N01', status_description='warn: feature deprecated with replacement. id is deprecated. It is replaced by elementId or consider using an application-generated id.', position=<SummaryInputPosition line=1, column=105, offset=104>, raw_classification='DEPRECATION', classification=<NotificationClassification.DEPRECATION: 'DEPRECATION'>, raw_severity='WARNING', severity=<NotificationSeverity.WARNING: 'WARNING'>, diagnostic_record={'_classification': 'DEPRECATION', '_severity': 'WARNING', '_position': {'offset': 104, 'line': 1, 'column': 105}, 'OPERATION': '', 'OPERATION_CODE': '0', 'CURRENT_SCHEMA': '/'}> for query: 'MATCH (n) WHERE n.name IS NOT NULL AND n.canonical_id IS NULL RETURN n.name AS name, labels(n) AS lbls, id(n) AS neo4j_id ORDER BY n.name'
INFO:__main__:Phase 9: quarantined 13098 orphan nodes
{
  "rebuild_id": "rebuild_20260517T094728+0000",
  "rebuild_type": "full",
  "status": "completed",
  "phases": [
    {
      "phase_number": 1,
      "phase_name": "V1\u2192V2 Migration",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 0.25,
      "notes": "statements=18/1"
    },
    {
      "phase_number": 2,
      "phase_name": "Schema Validation Gate",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 0.031000000017229468,
      "notes": "0 schema issues, 0 critical"
    },
    {
      "phase_number": 3,
      "phase_name": "Ingest dosha_food_rules_v2",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 168.06300000002375,
      "notes": ""
    },
    {
      "phase_number": 4,
      "phase_name": "Ingest Indian Nutrient Databank",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 23.64100000000326,
      "notes": ""
    },
    {
      "phase_number": 5,
      "phase_name": "Ingest USDA FoodData Central",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 106.43699999997625,
      "notes": ""
    },
    {
      "phase_number": 6,
      "phase_name": "Ingest AyurKOSH",
      "status": "skipped",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 0.0,
      "notes": "Source file not found: D:\\Engineering Masala\\Sem 7\\RasaCare\\Dev\\backend\\data\\ayurkosh.csv"
    },
    {
      "phase_number": 7,
      "phase_name": "Ingest Dr. Joshi Pathya-Apathya (LLM-extracted)",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 2.1560000000172295,
      "notes": ""
    },
    {
      "phase_number": 8,
      "phase_name": "Ingest Charaka Samhita V2",
      "status": "skipped",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 0.0,
      "notes": "Source file not found: D:\\Engineering Masala\\Sem 7\\RasaCare\\Dev\\backend\\data\\caraka_samhita_v2.csv"
    },
    {
      "phase_number": 9,
      "phase_name": "Merge Pass (V1 collapse + alias rebuild + dedup)",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 289.8279999999795,
      "notes": ""
    },
    {
      "phase_number": 10,
      "phase_name": "Verification Gate",
      "status": "completed",
      "nodes_created": 0,
      "edges_created": 0,
      "errors": [],
      "duration_seconds": 0.6720000000204891,
      "notes": "10/10 criteria passed"
    }
  ],
  "total_nodes_created": 0,
  "total_edges_created": 0,
  "total_errors": 0,
  "verification_passed": true,
  "snapshot_id": "snap_20260517T095722+0000",
  "started_at": "2026-05-17T09:47:28+00:00",
  "completed_at": "2026-05-17T09:57:23+00:00",
  "blocking_validation_issues": 0,
  "notes": ""
}



PS D:\Engineering Masala\Sem 7\RasaCare\Dev> // Count pathya/apathya edges per disease — should jump significantly
// : The term '//' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a path was 
included, verify that the path is correct and try again.
At line:1 char:1
+ // Count pathya/apathya edges per disease — should jump significantly
+ ~~
    + CategoryInfo          : ObjectNotFound: (//:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> MATCH (d:Disease)-[r]->(f:Food)
d:Disease : The term 'd:Disease' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or 
if a path was included, verify that the path is correct and try again.
At line:1 char:8
+ MATCH (d:Disease)-[r]->(f:Food)
+        ~~~~~~~~~
    + CategoryInfo          : ObjectNotFound: (d:Disease:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> WHERE type(r) IN ['IS_PATHYA_FOR','IS_APATHYA_FOR']
MATCH (d:Disease)-[r]->(f:Food)
r : The term 'd:Disease' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a 
path was included, verify that the path is correct and try again.
At line:1 char:12
+ WHERE type(r) IN ['IS_PATHYA_FOR','IS_APATHYA_FOR']
+            ~
    + CategoryInfo          : ObjectNotFound: (d:Disease:String) [Invoke-History], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException,Microsoft.PowerShell.Commands.InvokeHistoryCommand
 
Where-Object : A positional parameter cannot be found that accepts argument 'IN'.
At line:1 char:1
+ WHERE type(r) IN ['IS_PATHYA_FOR','IS_APATHYA_FOR']
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : InvalidArgument: (:) [Where-Object], ParameterBindingException
    + FullyQualifiedErrorId : PositionalParameterNotFound,Microsoft.PowerShell.Commands.WhereObjectCommand
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> RETURN d.canonical_id AS disease, type(r) AS rule_type, count(*) AS edges
MATCH (d:Disease)-[r]->(f:Food)
r : The term 'd:Disease' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a 
path was included, verify that the path is correct and try again.
At line:1 char:40
+ RETURN d.canonical_id AS disease, type(r) AS rule_type, count(*) AS e ...
+                                        ~
    + CategoryInfo          : ObjectNotFound: (d:Disease:String) [Invoke-History], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException,Microsoft.PowerShell.Commands.InvokeHistoryCommand
 
* : The term '*' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a path was 
included, verify that the path is correct and try again.
At line:1 char:63
+ ... TURN d.canonical_id AS disease, type(r) AS rule_type, count(*) AS edg ...
+                                                                 ~
    + CategoryInfo          : ObjectNotFound: (*:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> ORDER BY edges DESC;
ORDER : The term 'ORDER' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a 
path was included, verify that the path is correct and try again.
At line:1 char:1
+ ORDER BY edges DESC;
+ ~~~~~
    + CategoryInfo          : ObjectNotFound: (ORDER:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> // Spot-check the new conditions
// : The term '//' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or if a path was 
included, verify that the path is correct and try again.
At line:1 char:1
+ // Spot-check the new conditions
+ ~~
    + CategoryInfo          : ObjectNotFound: (//:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> MATCH (d:Disease {canonical_id:'YAKRUTROGA'})-[r:IS_PATHYA_FOR]-(f:Food)
d:Disease : The term 'd:Disease' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the spelling of the name, or 
if a path was included, verify that the path is correct and try again.
At line:1 char:8
+ MATCH (d:Disease {canonical_id:'YAKRUTROGA'})-[r:IS_PATHYA_FOR]-(f:Fo ...
+        ~~~~~~~~~
    + CategoryInfo          : ObjectNotFound: (d:Disease:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> RETURN f.name_mr, f.name_en LIMIT 10;
At line:1 char:17
+ RETURN f.name_mr, f.name_en LIMIT 10;
+                 ~
Missing argument in parameter list.
    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
    + FullyQualifiedErrorId : MissingArgument
 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> 







































PS D:\Engineering Masala\Sem 7\RasaCare\Dev> Get-Content "backend\kg\v2\KG_V2_REBUILD_PIPELINE.py" | Select-String -Pattern "joshi|pathya|apathya|phase_7|phase7|PATHYA|APATHYA|IS_PATH" -Context 2

  Phase 5  â€” USDA FoodData Central    (Tier 1)
  Phase 6  â€” AyurKOSH dataset         (Tier 2 classical)
> Phase 7  â€” joshi_pathya_apathya.csv (Tier 2 LLM-extracted)
  Phase 8  â€” Caraka Samhita V2 CSV    (Tier 1 classical)
  Phase 9  â€” Merge pass               (collapse V1 name-nodes, alias arrays)
          "phase": 6,
      },
>     "joshi_pathya_apathya": {
>         "path": _DATA_DIR / "joshi_pathya_apathya_v2.csv",
>         "source_name": "Dr. Joshi Pathya-Apathya (LLM-extracted)",
          "source_tier": 2,
          "entity_type": "food",
              (5, "usda"),
              (6, "ayurkosh"),
>             (7, "joshi_pathya_apathya"),
              (8, "caraka_samhita_v2"),
          ]


PS D:\Engineering Masala\Sem 7\RasaCare\Dev> 



CALL db.relationshipTypes()





Table
RAW



1
"TASTE_RULE"
2
"HAS_TEMPLATE"
3
"AGGRAVATES"
4
"PACIFIES"
Started streaming 4 records after 23 ms and completed after 23 ms.

CALL db.labels()





Table
RAW



1
"Entity"
2
"Dosha"
3
"Herb"
4
"Food"
5
"Taste"
6
"DietTemplate"






























PS D:\Engineering Masala\Sem 7\RasaCare\Dev> Get-Content "backend\etl\PIPELINE_ORCHESTRATOR.py" | Select-String -Pattern "joshi|pathya|apathya|phase.*7|7.*phase" -Context 4

          conflict_detection=False,  # Nutritional data â€” no Ayurvedic conflicts
      ))
  
  
> def run_joshi_extraction(
      orchestrator: PipelineOrchestrator,
      dry_run: bool = False,
  ) -> PipelineRunReport:
>     """Run the Dr. Joshi LLM-extracted Pathya/Apathya pipeline."""
      return orchestrator.run(PipelineConfig(
>         source_path=_PROJECT_ROOT / "DevDataset" / "llm_extracted_output" / "joshi_pathya_apathya.csv",
>         source_name="Dr. Joshi SHREEAROGYAM",
          source_tier=2,
          entity_type="food",
          source_type="llm_extracted",
          extraction_method="llm_extraction",
>         extraction_script="DevDataset/llm_extractions/joshi_v2/extract.py",
          dry_run=dry_run,
          conflict_detection=True,
      ))
  


PS D:\Engineering Masala\Sem 7\RasaCare\Dev> 
PS D:\Engineering Masala\Sem 7\RasaCare\Dev> Get-Content "backend\etl\KG_V2_INGESTOR.py" | Select-String -Pattern "joshi|pathya|apathya|condition_code|pathya_class|food_item|food_name|IS_PATH" -Context 4

      "HAS_GUNA",
      "CONTAINS_NUTRIENT",
      "BENEFICIAL_FOR",
      "CONTRAINDICATED_FOR",
>     "IS_PATHYA_FOR",
>     "IS_APATHYA_FOR",
      "ALIAS_OF",
      "DERIVED_FROM",
      "HAS_PRAKRITI_AFFINITY",
      "TREATS",
          provenance: ProvenanceRecord,
      ) -> NodeSpec:
          """Build a NodeSpec from an enriched food record."""
          cid = record.get("canonical_id", "")
>         name = record.get("canonical_name") or record.get("food_name") or record.get("name", "")
          aliases = record.get("aliases", [])
          if isinstance(aliases, str):
              aliases = [a.strip() for a in aliases.split(",") if a.strip()]
  


PS D:\Engineering Masala\Sem 7\RasaCare\Dev> 
























❯ WARNING: WeasyPrint not available (missing GTK3?). PDF generation will fail.                                                                               
                                                                               
● That warning means PDF generation (diet reports, prescriptions, etc.) will fail at runtime. It's a non-blocking warning — the rest of the API still works. 
                                                                                                                                                           
  The fix on Windows is to install the GTK3 runtime that WeasyPrint depends on. Let me check where it's used first.                                          
   
  Searched for 1 pattern, read 1 file (ctrl+o to expand)                                                                                                     
                                                            
● The graceful fallback is already in place — PDF endpoints will fail but nothing else breaks. To fix it on Windows, install the GTK3 runtime:               
                                                            
  1. Download GTK3 for Windows from the MSYS2/GTK installer:                                                                                                 
  https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases                                                                         
  Install the latest gtk3-runtime-*.exe.                                                                                                                     
  2. After install, restart your terminal so PATH picks up the GTK DLLs, then restart uvicorn.                                                               
                                                            
  Alternatively, if PDF generation isn't needed right now, the warning is harmless — the service already skips WeasyPrint gracefully. No code changes needed.
