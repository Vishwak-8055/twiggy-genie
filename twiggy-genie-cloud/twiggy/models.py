from typing import Literal, Annotated
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

City = Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]
PaymentMethod = Literal["cod","upi","card","wallet","netbanking"]
Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
CENTRES = {"Bengaluru":(12.9716,77.5946),"Mumbai":(19.076,72.8777),"Delhi":(28.6139,77.209),"Hyderabad":(17.385,78.4867),"Chennai":(13.0827,80.2707),"Pune":(18.5204,73.8567)}
ALLERGENS = {"peanut","tree_nut","dairy","gluten","soy","egg","shellfish"}
ALIASES = {"peanuts":"peanut","tree nuts":"tree_nut","tree nut":"tree_nut","tree-nut":"tree_nut","milk":"dairy","eggs":"egg","prawns":"shellfish","shrimp":"shellfish","wheat":"gluten","soya":"soy"}
class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Profile(Strict):
    diet: Diet = "veg"
    allergens: list[str] = Field(default_factory=list,max_length=20)
    city: City
    budget: int = Field(default=500, ge=1, le=100000)
    address: str | None = Field(default=None,max_length=500)
    lat: float | None = Field(default=None,ge=-90,le=90)
    lng: float | None = Field(default=None,ge=-180,le=180)

    @field_validator("allergens")
    @classmethod
    def normalize(cls, v):
        out = sorted(set(ALIASES.get(a.strip().lower(),a.strip().lower()) for a in v))
        if any(a not in ALLERGENS for a in out): raise ValueError("Unknown allergen; supported categories: "+", ".join(sorted(ALLERGENS)))
        return out

    @model_validator(mode="after")
    def coords(self):
        if (self.lat is None)!=(self.lng is None): raise ValueError("Provide both latitude and longitude")
        return self

class Signup(Strict):
    email: str = Field(min_length=5,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10,max_length=128)
    profile: Profile
    name: str = Field(default="",max_length=80)
class Login(Strict):
    email: str = Field(min_length=5,max_length=254)
    password: str = Field(min_length=1,max_length=128)

class Dish(Strict):
    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg","egg","nonveg"]
    jain_friendly: bool
    spice_level: int = Field(ge=0,le=5)
    allergens: list[str]
    price: int = Field(ge=0)
    prep_minutes: int = Field(ge=0)
    rating: float
class Restaurant(Strict):
    id: str
    name: str
    city: City
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int

class MenuDish(Dish):
    eta_minutes: int
    eligible: bool
    blocked_reasons: list[str]
class RestaurantMatch(Strict):
    id: str
    name: str
    city: City
    cuisine: str
    rating: float
    is_open: bool
    price_band: int
    distance_km: float
    matching_dishes: list[MenuDish]
    match_count: int
    min_price: int
    eta_minutes: int
class CartItem(Strict):
    dish_id: str
    restaurant_id: str
    restaurant_name: str
    name: str
    quantity: int
    unit_price: int
    line_total: int
    spice_level: int | None = None
    eta_minutes: int
    veg_type: str
    allergens: list[str]
    jain_friendly: bool
class Cart(Strict):
    items: list[CartItem]
    total: int
    eta_minutes: int
    budget: int
    version: int
    currency: Literal["INR"]="INR"
class Preview(Strict):
    confirmation_id: str
    expires_at: int
    cart: Cart
    requires_additional_confirmation: bool
    ready_to_place: bool
    message: str
    payment_method: PaymentMethod = "cod"
    payment_status: Literal["SIMULATED_NOT_CHARGED"] = "SIMULATED_NOT_CHARGED"
class Order(Strict):
    order_id: str
    status: Literal["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED","CANCELLED"]
    created_at: float
    cart: Cart
    city: City
    address: str
    simulated: Literal[True] = True
    payment_method: PaymentMethod = "cod"
    payment_status: Literal["SIMULATED_NOT_CHARGED"] = "SIMULATED_NOT_CHARGED"

Positive = Annotated[int,Field(ge=1,le=100000)]
Qty = Annotated[int,Field(ge=0,le=100)]
Limit = Annotated[int,Field(ge=1,le=120)]
Minutes = Annotated[int,Field(ge=1,le=240)]
Spice = Annotated[int,Field(ge=0,le=5)]
Rating = Annotated[float,Field(ge=0,le=5)]


class RequestGuard(Strict):
    """Additional per-conversation constraints; may only narrow profile rules."""
    diet: Diet|None=None
    veg_type: Literal["veg","egg","nonveg"]|None=None
    allergens: list[str]=Field(default_factory=list,max_length=7)
    max_eta_minutes: Minutes|None=None
    min_spice: Spice|None=None
    max_spice: Spice|None=None
    @field_validator("allergens")
    @classmethod
    def known(cls,values):
        if not set(values)<=ALLERGENS:raise ValueError("Unknown allergen")
        return sorted(set(values))


class BatchItem(Strict):
    dish_id: str = Field(min_length=1,max_length=40)
    quantity: Annotated[int,Field(ge=1,le=100)] = 1
