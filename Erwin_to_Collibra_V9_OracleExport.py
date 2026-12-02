from bs4 import BeautifulSoup
import json
import string
from requests import get
from requests import post
from requests import patch
import json
import requests
from collections import defaultdict
import glob
import os
from dotenv import load_dotenv

load_dotenv()



source_target = defaultdict(list)

data = ""
try:
    with open("./input.json", "r") as file:
        data = json.load(file)
except Exception as e:
    print(f"Exception found: {e}")

#print(data)
url=data['Collibra']['url']
url_add_assets=url+'/rest/2.0/assets'
url_add_rel=url+'/rest/2.0/relations'

userid=data['Collibra']['userid']
password=data['Collibra']['password']
entities_file=data['Erwin files']["entities_file"]
sa_file=data['Erwin files']["sa_file"]
models_file=data['Erwin files']["models_file"]  
entity_asset_type_id=data['Asset Types']['entity_asset_type_id']
data_attribute_asset_type_id=data['Asset Types']['data_attribute_asset_type_id']  
column_asset_type_id=data['Asset Types']['column_asset_type_id']
table_asset_type_id=data['Asset Types']['table_asset_type_id']
description_type_id=data['Asset Types']['description_type_id']
dq_rule_type_id=data['Asset Types']['dq_rule_type_id']
sa_asset_type_id=data['Asset Types']['sa_asset_type_id']
model_asset_type_id=data['Asset Types']['model_asset_type_id']
logical_data_type_atr_id=data['Attribute types']['logical_data_type_atr_id']
physical_data_type_attr_id=data['Attribute types']['physical_data_type_attr_id']
null_attr_type_id=data['Attribute types']['null_attr_type_id']
primary_key_type_id=data['Attribute types']['primary_key_type_id']
is_fk_attr_type_id=data['Attribute types']['is_fk_attr_type_id']
physical_only_type_id=data['Attribute types']['physical_only_type_id']
logical_only_type_id=data['Attribute types']['logical_only_type_id']
domain_attr_type_id=data['Attribute types']['domain_attr_type_id']
id_attr_type_id=""

data_asset_groups_data_asset_rel=data['Relations types']['data_asset_groups_data_asset_rel']
data_attribute_to_column_relation=data['Relations types']['data_attribute_to_column_relation']
asset_governed_by_gov_asset_rel_type_id=data['Relations types']['asset_governed_by_gov_asset_rel_type_id']
data_entity_contains_data_attribute_rel_id=data['Relations types']['data_entity_contains_data_attribute_rel_id']
column_to_table_rel_id=data['Relations types']['column_to_table_rel_id']
asset_governed_by_gov_asset_rel_type_id=data['Relations types']['asset_governed_by_gov_asset_rel_type_id']
member_represented_by_sa_rel_type_id=data['Relations types']['member_represented_by_sa_rel_type_id']
data_attr_targets_data_attr=data['Relations types']['data_attr_targets_data_attr']
    
logicalDomainId=data['Domains']['logicalDomainId']
#restrictions_domain_id=data['Domains']['restrictions_domain_id']
physicaldomainId=data['Domains']['physicaldomainId']
model_domain_id=data['Domains']['model_domain_id']

physicaldomainId=data['Domains']['physicaldomainId'] 
data_model_asset_type_id='00000000-0000-0000-0000-000000031003'
data_mode_contains_data_entity_rel_id='00000000-0000-0000-0000-000000007046'


COLLIBRA_BASE_URL = os.environ["COLLIBRA_BASE_URL"].rstrip("/")
CLIENT_ID = os.environ["CLIENT_ID"]
CLIENT_SECRET = os.environ["CLIENT_SECRET"]
#requests.get(COLLIBRA_BASE_URL,verify=False)

def get_access_token() -> str:

#"Request a JWT access token via the OAuth2 client_credentials grant."""

        resp = requests.post(

        f"{COLLIBRA_BASE_URL}/rest/oauth/v2/token",

        auth=(CLIENT_ID, CLIENT_SECRET), # HTTP Basic auth

        data={"grant_type": "client_credentials"}, # form-urlencoded body

        headers={"Content-Type": "application/x-www-form-urlencoded"},

        timeout=30,

        )

        print(resp.status_code, resp.text)

        print(resp)

        resp.raise_for_status()

        token_data = resp.json()

        print("token data",token_data)

        return token_data["access_token"] # token_type is always "Bearer"
 

def collibra_get(path: str, token: str, **params) -> dict:

#"""Call a Collibra REST endpoint with the Bearer token."""

        resp = requests.get(

        f"{COLLIBRA_BASE_URL}{path}",

        headers={"Authorization": f"Bearer {token}"},

        params=params,

        timeout=30,

        )

        resp.raise_for_status()

        return resp.json()

token = get_access_token()

headers={"Authorization": f"Bearer {token}"}

def create_asset(url, userid, password, name, displayName, domainId, typeId):
   try:
     url_add_assets=url+'/rest/2.0/assets'
     response=post(url_add_assets,headers=headers,json={"name": name,"displayName": displayName, "domainId": domainId, "typeId":typeId})
     data = json.loads(response.text)
     print("creation of asset:", data)
     asset_id = data.get("id")
   except:
     print("An exception occurred")
      
   return asset_id
   
def add_relation(url, userid, password, sourceId, targetId, typeId):
   url_add_rel=url+'/rest/2.0/relations'
   response=post(url_add_rel, headers=headers, json={"sourceId": sourceId, "targetId": targetId, "typeId":typeId} )
   data = json.loads(response.text)

   return data

def add_attribute(url, userid, password, assetId, typeId, value):
   url_add_attr=url+'/rest/2.0/attributes'
   response=post(url_add_attr, headers=headers, json={"assetId": assetId, "typeId": typeId, "value": value} )
   data = json.loads(response.text)

   return data

def process_erwin_file(file_name):

    try:
        with open(file_name,'r',encoding='utf-8') as file:
            your_xml=file.read()
    except Exception as e:
        print(f"Exception found: {e}")

    ingestentities = BeautifulSoup(your_xml, "xml")

    data_model_name= file_name.rpartition(".")[0]
    before, delimiter, after = data_model_name.partition("/")
   
    data_model_name=after

    data_model_asset_id=create_asset(url, userid, password, data_model_name, data_model_name, logicalDomainId, data_model_asset_type_id)

    asset_ids_to_uuids={}


    entities = ingestentities.find_all("Entity")

    #print("entities:",entities)
    for entity in entities:
        for entityprop in entity.find_all("EntityProps"):
            entityname=str(entityprop.find("Name")).split(">")[1].split("<")[0]
            #print("entityname:",entityname)
            tablename=str(entity.find("Physical_Name")).split(">")[1].split("<")[0]
            entity_asset_id=create_asset(url, userid, password, entityname, entityname, logicalDomainId, entity_asset_type_id)
            table_asset_id=create_asset(url, userid, password, tablename, tablename, physicaldomainId, table_asset_type_id)
            model_response_rel=add_relation(url, userid, password, entity_asset_id, data_model_asset_id, data_mode_contains_data_entity_rel_id)
            print("adding data model contains entity:", model_response_rel)
            
            entity_description=''
            if entityprop.find("Definition") :
                entity_description=str(entityprop.find("Definition")).split(">")[1].split("<")[0]
            else: 
                continue
            
            entity_comment=str(entityprop.find("Comment")).split(">")[1].split("<")[0]

            response_add_description=add_attribute(url, userid, password, entity_asset_id, description_type_id, entity_description)
            #print("adding description to entity:",response_add_description)
            #print("description:",entity_description)
            #print("comment:",entity_comment)


            #print("table name:",tablename)
            #print("entity id:",entity_asset_id)
        for attr in entity.find_all("Attribute_Groups"):
            for attribute in attr.find_all("Attribute"):
                
            
                attribute_id=attribute.find("id")
                print(attribute)         
                attribute_id = attribute['id'][1:-1]

        
                for attributeprop in attribute.find_all("AttributeProps"):
                    

                    #print("attribute:", attribute)
                    #print("attribute:",attributeprop)
                    attr_name=str(attributeprop.find("Name")).split(">")[1].split("<")[0]
                    #print("attribute name:",attr_name)
                    attr_full_name=entityname+"."+attr_name
                    #print("attr full name:",attr_full_name)
                    attribute_asset_id=create_asset(url, userid, password, attr_full_name, attr_name, logicalDomainId, data_attribute_asset_type_id)

                    asset_ids_to_uuids[attribute_id] = attribute_asset_id
                    print("!!!!!!!!!!!!!!",asset_ids_to_uuids)
                    if attributeprop.find("Parent_Attribute"):
                        source_attr=str(attributeprop.find("Parent_Attribute")).split(">")[1].split("<")[0]
                        source_attr_clean=source_attr[1:-1]
                        source_target[source_attr_clean].append(attribute_asset_id) 
                        #d["key2"].append("value1")
                        print("source target:",source_target)
                        
                    #print("attribut id:",attribute_asset_id)
                    #print("attribute:", attr_full_name)
                    response_rel=add_relation(url, userid, password, entity_asset_id, attribute_asset_id, data_entity_contains_data_attribute_rel_id)
                    print(response_rel)
                    column=str(attributeprop.find("Physical_Name")).split(">")[1].split("<")[0]
                    column_fullname=entityname+'.'+column
                    #print("column:",column)
                    column_asset_id=create_asset(url, userid, password, column_fullname, column, physicaldomainId, column_asset_type_id)
                    #print("column id:",column_asset_id)
                    table_to_col_response_rel=add_relation(url, userid, password, column_asset_id, table_asset_id, column_to_table_rel_id)
                    attr_to_column_rel=add_relation(url, userid, password, attribute_asset_id, column_asset_id, data_attribute_to_column_relation)
                    #print("attr to column:",attr_to_column_rel)
                    resonse_add_column_id=add_attribute(url, userid, password, column_asset_id, id_attr_type_id, attribute_id)
                    resonse_add_attr_id=add_attribute(url, userid, password, attribute_asset_id, id_attr_type_id, attribute_id)
                    resonse_add_attr_id2=add_attribute(url, userid, password, column_asset_id, id_attr_type_id, attribute_id)

                    is_null=""
                    attr_comment=''
                    type=''
                    attr_order=''
                    attr_physical_order=''
                    parent_domain=''


                    if attribute.find("Null_Option") :
                        is_null=str(attributeprop.find("Null_Option")).split(">")[1].split("<")[0]
                    else: 
                        continue
                        
                        
                    if attribute.find("Comment") :
                        attr_comment=str(attributeprop.find("Comment")).split(">")[1].split("<")[0]
                    else: 
                        continue
                        
                        
                    if attribute.find("Type") :
                        type=str(attributeprop.find("Type")).split(">")[1].split("<")[0]
                    else: 
                        continue
                        
                    if attribute.find("Order") :
                        attr_order=str(attributeprop.find("Order")).split(">")[1].split("<")[0]
                    else: 
                        continue
                        
                    if attribute.find("Physical_Order") :
                        attr_physical_order=str(attributeprop.find("Physical_Order")).split(">")[1].split("<")[0]
                    else: 
                        continue

                    if attribute.find("Parent_Domain") :
                        parent_domain=str(attributeprop.find("Parent_Domain")).split(">")[1].split("<")[0]
                    else: 
                        continue
                        
                        
        
                    final_attr_comment="Comment: "+attr_comment+", Is Null: "+is_null+", Order: "+attr_order+", Physical Order: "+attr_physical_order+", Parent Domain: "+parent_domain
        
            #   is_PK=str(attr.find("Is_PK")).split(">")[1].split("<")[0]

                    response_add_attr_4=add_attribute(url, userid, password, attribute_asset_id, description_type_id, final_attr_comment)
                    print("adding attributes to attrbute:",response_add_attr_4)





    for source in source_target.keys():
            
        
        source_uuid=asset_ids_to_uuids[source]
        print("source id",source_uuid)

        for target in source_target[source]:
            
            
            #target_uuid=source_target[source]
            #print("target id",target_uuid)
            source_target_response_rel=add_relation(url, userid, password, source_uuid, target, data_attr_targets_data_attr)
            print ("rel", source_target_response_rel)
            
    return



list_of_files = glob.glob('./*.xml')           # create the list of files
for file_name in list_of_files:
  FI = open(file_name, 'r')
   
  response=process_erwin_file(file_name)
  print("response", response)
  FI.close()
   
    






