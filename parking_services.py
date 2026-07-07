from sqlalchemy.orm import Session
from ss11_b1_models import PakingModel

def create_parking (db:Session,slot_code: str , zone_name:str,max_weight:int):
    new_parking = PakingModel(
        slot_code = slot_code.upper(),
        zone_name = zone_name.capitalize(),
        max_weight = max_weight
    )
    db.add(new_parking)
    db.commit()
    db.refresh(new_parking)
    return new_parking

def get_parking(db:Session):
    list_parking = db.query(PakingModel).all()
    return list_parking

def get_parking_by_id(db:Session,id:int):
    parking = db.query(PakingModel).filter(PakingModel.id == id).first()
    return parking

def get_parking_by_code(db:Session,code:str):
    parking = db.query(PakingModel).filter(PakingModel.slot_code == code.upper()).first()
    return parking

