#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <string>
#include <utility>
#include <vector>
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
#define SWAP(a,b) std::swap(a,b)
struct String : std::string { using std::string::string; bool is_empty()const{return empty();} };
struct Dictionary{};struct Variant{};struct Basis{};struct AABB{};
struct Vector3i;
struct Vector3 {
	float x=0,y=0,z=0;
	Vector3()=default;
	Vector3(float a,float b,float c):x(a),y(b),z(c){}
	explicit Vector3(const Vector3i&);
	float &operator[](int i){return i==0?x:i==1?y:z;}
	float operator[](int i)const{return i==0?x:i==1?y:z;}
	Vector3 operator+(Vector3 v)const{return{x+v.x,y+v.y,z+v.z};}
	Vector3 operator-(Vector3 v)const{return{x-v.x,y-v.y,z-v.z};}
	Vector3 operator*(float a)const{return{x*a,y*a,z*a};}
	Vector3 operator/(float a)const{return{x/a,y/a,z/a};}
	Vector3 &operator+=(Vector3 v){x+=v.x;y+=v.y;z+=v.z;return *this;}
	Vector3 cross(Vector3 v)const{return{y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x};}
	bool operator==(Vector3 v)const{return x==v.x&&y==v.y&&z==v.z;}
	bool operator!=(Vector3 v)const{return !(*this==v);}
	bool is_finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
	Vector3 round()const{return{std::round(x),std::round(y),std::round(z)};}
};
struct Vector3i {
	int x=0,y=0,z=0;
	Vector3i()=default;
	Vector3i(int a,int b,int c):x(a),y(b),z(c){}
	explicit Vector3i(Vector3 a):x(int(a.x)),y(int(a.y)),z(int(a.z)){}
	int &operator[](int i){return i==0?x:i==1?y:z;}
	int operator[](int i)const{return i==0?x:i==1?y:z;}
	Vector3i operator+(Vector3i v)const{return{x+v.x,y+v.y,z+v.z};}
	Vector3i operator-(Vector3i v)const{return{x-v.x,y-v.y,z-v.z};}
	bool operator==(Vector3i v)const{return x==v.x&&y==v.y&&z==v.z;}
	bool operator!=(Vector3i v)const{return !(*this==v);}
};
inline Vector3::Vector3(const Vector3i &v):x(float(v.x)),y(float(v.y)),z(float(v.z)){}
namespace Math {inline bool is_finite(float x){return std::isfinite(x);}inline float floor(float x){return std::floor(x);}}
template<class T> struct LocalVector {
	std::vector<T> v;
	LocalVector()=default;
	explicit LocalVector(const LocalVector &other):v(other.v){}
	LocalVector(LocalVector &&)=default;
	LocalVector &operator=(const LocalVector &)=default;
	LocalVector &operator=(LocalVector &&)=default;
	uint32_t size()const{return uint32_t(v.size());}
	void clear(){v.clear();}
	bool is_empty()const{return v.empty();}
	void resize(uint32_t n){v.resize(n);}
	void resize_initialized(uint32_t n){v.resize(n);}
	T &operator[](uint32_t i){return v[i];}
	const T &operator[](uint32_t i)const{return v[i];}
	void push_back(T x){v.push_back(x);}
	void sort(){std::sort(v.begin(),v.end());}
	auto begin(){return v.begin();}auto end(){return v.end();}
	auto begin()const{return v.begin();}auto end()const{return v.end();}
};
