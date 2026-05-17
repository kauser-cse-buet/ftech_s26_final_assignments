from pydantic import BaseModel, Field, field_validator


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=1, max_length=30, description='Unique username for the user')
    firstname: str = Field(min_length=1, max_length=30, description='First name of the user')
    lastname: str = Field(min_length=1, max_length=30, description='Last name of the user')
    balance: float = Field(ge=0.0, description='Initial balance for the user account', default=0.0)


class UpdateUserBalanceRequest(BaseModel):
    username: str = Field(min_length=1, max_length=30, description='Username of the user')
    new_balance: float = Field(ge=0.0, description='New balance for the user account')


class CreatePortfolioRequest(BaseModel):
    name: str = Field(min_length=1, max_length=30, description='Portfolio name')
    description: str = Field(min_length=1, max_length=500, description='Portfolio description')
    username: str = Field(min_length=1, max_length=30, description='Owner username')


class LiquidateInvestmentRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=10, description='Security ticker symbol')
    quantity: int = Field(gt=0, description='Number of shares to liquidate')


class ExecutePurchaseOrderRequest(BaseModel):
    portfolio_id: int = Field(gt=0, description='ID of the portfolio to purchase securities for')
    ticker: str = Field(min_length=1, max_length=10, description='Security ticker symbol')
    quantity: int = Field(gt=0, description='Number of shares to purchase')


class BuyOrderRequest(BaseModel):
    portfolio_id: int = Field(gt=0, description='ID of the portfolio to buy into')
    ticker: str = Field(min_length=1, max_length=10, description='Security ticker symbol')
    quantity: int = Field(gt=0, description='Number of shares to buy')


class SellOrderRequest(BaseModel):
    portfolio_id: int = Field(gt=0, description='ID of the portfolio to sell from')
    ticker: str = Field(min_length=1, max_length=10, description='Security ticker symbol')
    quantity: int = Field(gt=0, description='Number of shares to sell')


class GrantAccessRequest(BaseModel):
    username: str = Field(min_length=1, max_length=30, description='Username to grant access to')
    role: str = Field(description='Access role: viewer or manager')

    @field_validator('role')
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ('viewer', 'manager'):
            raise ValueError('role must be "viewer" or "manager"')
        return v
