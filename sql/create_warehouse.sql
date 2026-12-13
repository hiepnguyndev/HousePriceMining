-- Kho dữ liệu nhà đất (star schema) cho SQL Server
IF DB_ID(N'KhoNhaDat') IS NULL CREATE DATABASE KhoNhaDat;
GO
USE KhoNhaDat;
GO
-- Bảng tên cũ của các bản trước
DROP TABLE IF EXISTS SuKien_TinBan;
DROP TABLE IF EXISTS Chieu_ViTri, Chieu_PhapLy, Chieu_NoiThat, Chieu_Huong, Chieu_PhanKhucGia;
DROP TABLE IF EXISTS SuKienTinBan;
DROP TABLE IF EXISTS ChieuViTri, ChieuPhapLy, ChieuNoiThat, ChieuHuong, ChieuPhanKhucGia;
DROP TABLE IF EXISTS Fact_TinBan;
DROP TABLE IF EXISTS Dim_ViTri, Dim_PhapLy, Dim_NoiThat, Dim_Huong, Dim_PhanKhucGia;
GO
CREATE TABLE Dim_ViTri (
    MaViTri INT PRIMARY KEY,
    TinhThanh NVARCHAR(100) NOT NULL,
    QuanHuyen NVARCHAR(100) NOT NULL
);
CREATE TABLE Dim_PhapLy  (MaPhapLy INT PRIMARY KEY, TinhTrangPhapLy NVARCHAR(200) NOT NULL);
CREATE TABLE Dim_NoiThat (MaNoiThat INT PRIMARY KEY, TinhTrangNoiThat NVARCHAR(200) NOT NULL);
CREATE TABLE Dim_Huong   (MaHuong INT PRIMARY KEY, TenHuong NVARCHAR(100) NOT NULL);
CREATE TABLE Dim_PhanKhucGia (
    MaPhanKhuc INT PRIMARY KEY,
    TenPhanKhuc NVARCHAR(50) NOT NULL,
    GiaTu BIGINT NOT NULL,   -- VNĐ, tính cả mốc này
    GiaDen BIGINT NULL       -- VNĐ, không tính mốc này
);
CREATE TABLE Fact_TinBan (
    MaTin INT PRIMARY KEY,
    MaViTri INT NOT NULL REFERENCES Dim_ViTri,
    MaPhapLy INT NOT NULL REFERENCES Dim_PhapLy,
    MaNoiThat INT NOT NULL REFERENCES Dim_NoiThat,
    MaHuongNha INT NOT NULL REFERENCES Dim_Huong,
    MaHuongBanCong INT NOT NULL REFERENCES Dim_Huong,
    MaPhanKhuc INT NOT NULL REFERENCES Dim_PhanKhucGia,
    DienTich DECIMAL(10,2) NOT NULL,
    MatTien DECIMAL(10,2) NULL,
    DuongVao DECIMAL(10,2) NULL,
    SoTang INT NULL,
    SoPhongNgu INT NULL,
    SoPhongTam INT NULL,
    GiaBan BIGINT NOT NULL,       -- VNĐ
    GiaMoiM2 BIGINT NOT NULL      -- VNĐ/m2
);
GO
