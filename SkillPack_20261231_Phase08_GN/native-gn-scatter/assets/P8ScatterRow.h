// Optional UHT schema for a disposable UE test module. Not compiled in Blender.
#pragma once
#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "P8ScatterRow.generated.h"

USTRUCT(BlueprintType)
struct FP8ScatterRow : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") int32 PointKey = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") int32 VariantId = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") FVector GnPosition = FVector::ZeroVector;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") FRotator GnRotation = FRotator::ZeroRotator;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") FVector GnScale = FVector::OneVector;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") float RadiusCm = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") float RoadCm = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") float EditedRoadCm = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") float CutCm = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") float SlopeDeg = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") int32 BaseKeep = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") int32 CutKeep = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") int32 RouteKeep = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="P8") int32 SpacingLock = 0;
};
