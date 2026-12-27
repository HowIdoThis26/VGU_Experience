import json
from models import ThreatRecord
def load_file(path): 
    with open(path, encoding="utf-8") as file :
        data = json.load(file)
    list_records = []
    for id, records in data.items() : 
        for record in records: 
            record["id"] = id
            list_records.append(record)
    list_objects = []
    for record in list_records: 
        a = ThreatRecord(id = record["id"], url = record["url"], url_status = record["url_status"], url_link= record["urlhaus_link"],
                        threat = record["threat"], tags = record["tags"], reporter = record["reporter"],
                        dateadded= record["dateadded"], last_online=record.get("last_online"))
        list_objects.append(a)
    return list_objects
