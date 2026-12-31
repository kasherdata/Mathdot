extends RefCounted
const K = 64
# Integer cycle frequencies create a seamless unit-square material for a fair
# comparison to a generated repeated hardware mipmap texture.
const CARRIER = Vector2(5, 7) * TAU
const MOD_Q = Vector2(2, 3) * TAU
const MOD_H = Vector2(3, -2) * TAU
const B = 2.7
const C = 1.8
const P = 0.8
const S = 1.3

static func bessel_j(n: int, z: float) -> float:
	if n < 0:
		return (-1.0 if (-n) % 2 else 1.0) * bessel_j(-n,z)
	var t = 1.0
	for i in range(1,n+1): t *= z / (2.0*i)
	var acc = t
	for j in range(1,50):
		t *= -(z*z*.25)/(j*(n+j))
		acc += t
		if abs(t) < 1e-15: break
	return acc

static func build() -> Array:
	var terms = []
	for n in range(-14,15):
		for j in range(-14,15):
			var a = bessel_j(n,B)*bessel_j(j,C)
			if abs(a) > 1e-15:
				var f = CARRIER + n*MOD_Q + j*MOD_H
				terms.append(Vector4(f.x,f.y,n*P+j*S,a))
	terms.sort_custom(func(x,y): return abs(x.w)>abs(y.w))
	return terms

static func sinc(x: float) -> float:
	return 1.0 if abs(x)<1e-8 else sin(x)/x

static func filtered(terms: Array, u: Vector2, v: Vector2, count: int = K) -> PackedVector4Array:
	var result = PackedVector4Array()
	for i in range(min(count,terms.size())):
		var t: Vector4=terms[i]
		var f=Vector2(t.x,t.y)
		result.append(Vector4(t.x,t.y,t.z,t.w*sinc(f.dot(u)*.5)*sinc(f.dot(v)*.5)))
	return result

static func point(p: Vector2) -> float:
	return .5 + .5*cos(CARRIER.dot(p)+B*sin(MOD_Q.dot(p)+P)+C*sin(MOD_H.dot(p)+S))

static func evaluate(terms: PackedVector4Array, p: Vector2) -> float:
	var acc=0.0
	for t in terms: acc += t.w*cos(Vector2(t.x,t.y).dot(p)+t.z)
	return .5+.5*acc

static func midpoint(p: Vector2,u:Vector2,v:Vector2, n:int) -> float:
	var acc=0.
	for i in range(n):
		for j in range(n):
			acc+=point(p+u*((i+.5)/n-.5)+v*((j+.5)/n-.5))
	return acc/(n*n)

static func make_texture(size:int=256) -> ImageTexture:
	var image=Image.create(size,size,false,Image.FORMAT_RGBA8)
	# Encode scalar intensity, then colorize equally in shader for all panels.
	for y in range(size):
		for x in range(size):
			var q=point(Vector2(x+.5,y+.5)/size)
			image.set_pixel(x,y,Color(q,q,q,1.0))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
