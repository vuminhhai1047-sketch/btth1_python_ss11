from fastapi import FastAPI,HTTPException,Depends,status,Request
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session 
from ss11_b1_database import get_db
from ss11_b1_parking_service import create_parking,get_parking,get_parking_by_id,get_parking_by_code
from sqlalchemy import text 
from datetime import datetime
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from typing import Optional,Any

app = FastAPI()
class BaseResponse(BaseModel):
    status_code:int
    message:str
    data: Optional[Any] = None
    error: Optional[Any] = None
    time_stamp:str
    path:str

def create_response(request:Request,status_code:str,message:str,data=None,error=None):
    return BaseResponse(
        status_code=status_code,
        message=message,
        data=data,
        error=error,
        time_stamp=datetime.now().isoformat(),
        path=request.url.path
    )

@app.exception_handler(HTTPException)
def http_exception_handler(request:Request,exc:HTTPException):
    if isinstance(exc.detail,dict):
        message = exc.detail.get('message')
        error = exc.detail.get('error')
    else:
        message = "Failed"
        error = str(exc.detail)
    response = create_response(
        request,
        exc.status_code,
        message=message,
        error=error
    )
    return JSONResponse(
        content=response.model_dump(),
        status_code=exc.status_code
    )

@app.exception_handler(Exception)
def global_exception_handler(request:Request,exc:Exception):
    response = create_response(
        request,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "Lỗi hệ thống",
        error= str(exc)
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response.model_dump()
    )

@app.exception_handler(RequestValidationError)
def validation_error(request:Request,exc:RequestValidationError):
    response = create_response(
        request,
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        'Lỗi nhập liệu từ phía client',
        error = exc.errors()
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=response.model_dump()
    )

class CreateParking(BaseModel):
    slot_code: str 
    zone_name:str = Field(min_length=3)
    max_weight:int = Field(gt=0)

@app.get('/test')
def test_connection(db:Session = Depends(get_db)):
    try:
        db.execute(text('SELECT 1'))
        return{
            "message":"success"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    
    
@app.get('/parking_slots')
def get_all_parking(request:Request,db:Session = Depends(get_db)):
    list_parking = get_parking(db)
    data_res = []
    for p in list_parking:
        data_res.append({
            'id':p.id,
            'slot_code':p.slot_code,
            'zone_name':p.zone_name,
            'max_weight':p.max_weight,
            'is_available':p.is_available
        })

    if not data_res:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Danh sach trong"
        )
    
    return create_response(
        request,
        status.HTTP_200_OK,
        'Success',
        data_res
    )

@app.get('/parkings/{parking_id}')
def get_parking_by_ids(request:Request,parking_id: int,db:Session = Depends(get_db)):
    parking = get_parking_by_id(db,parking_id)
    data_res = {
        'id':parking.id,
        'slot_code':parking.slot_code,
        'zone_name':parking.zone_name,
        'max_weight':parking.max_weight,
        'is_available':parking.is_available
    }
    if not parking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking not found"
        )
    return create_response(
        request,
        status.HTTP_200_OK,
        'Success',
        data_res
    )

@app.post('/parkings')
def create_parkings(request:Request,parking:CreateParking,db:Session = Depends(get_db)):
    try: 
        found_parking = get_parking_by_code(db,parking.slot_code)
        if found_parking:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mã chỗ đã tồn tại trong hệ thống"
            )
        new_parking = create_parking(
            db,parking.slot_code,parking.zone_name,parking.max_weight
        )
        data_res = {
            'id':new_parking.id,
            'slot_code':new_parking.slot_code,
            'zone_name':new_parking.zone_name,
            'max_weight':new_parking.max_weight,
            'is_available':new_parking.is_available
        }
        return create_response(
            request,
            status.HTTP_201_CREATED,
            'Success',
            data_res
        )
    except HTTPException as httpERR:
        raise httpERR
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    