; makensis -DJUEGO=/ruta/ElBosque -DSALIDA=/ruta/Instalar-ElBosque.exe campana.nsi
Unicode true
!ifndef JUEGO
  !error "Define JUEGO con la carpeta que contiene ElBosque.exe y LEEME.txt."
!endif
!ifndef SALIDA
  !error "Define SALIDA con una ruta nueva al ejecutable de distribución."
!endif
!if ! /FileExists "${JUEGO}/ElBosque.exe"
  !error "Falta ElBosque.exe en JUEGO."
!endif
!if ! /FileExists "${JUEGO}/LEEME.txt"
  !error "Falta LEEME.txt en JUEGO."
!endif
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
Name "El bosque de los olvidados"
OutFile "${SALIDA}"
RequestExecutionLevel user
InstallDir "$DOCUMENTS\El bosque de los olvidados"
SetCompressor /SOLID lzma
SetOverwrite off
ShowInstDetails show
BrandingText "El bosque de los olvidados"

!define MUI_DIRECTORYPAGE_TEXT_TOP "Elige una carpeta nueva o vacía para guardar el juego. Para jugar, abre ElBosque.exe desde esa carpeta."
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE ComprobarCarpeta
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "El juego está listo"
!define MUI_FINISHPAGE_TEXT "Abre ElBosque.exe en la carpeta que elegiste para empezar la partida."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION MostrarCarpeta
!define MUI_FINISHPAGE_RUN_TEXT "Mostrar la carpeta del juego"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "Spanish"

Var Obra
Var Padre

Function MostrarCarpeta
    ExecShell "open" "$INSTDIR"
FunctionEnd

; Devuelve "si" para una ruta nueva o un directorio normal sin entradas.
Function SePuedeUsar
    System::Call 'kernel32::GetFileAttributesW(w "$INSTDIR") i .r0'
    ${If} $0 == -1
        Push "si"
        Return
    ${EndIf}
    IntOp $1 $0 & 0x410 ; DIRECTORY | REPARSE_POINT
    ${If} $1 != 0x10
        Push "no"
        Return
    ${EndIf}
    ClearErrors
    FindFirst $0 $1 "$INSTDIR\*"
    ${If} ${Errors}
        Push "no"
        Return
    ${EndIf}
    siguiente:
        ${If} $1 == ""
            FindClose $0
            Push "si"
            Return
        ${EndIf}
        ${If} $1 != "."
        ${AndIf} $1 != ".."
            FindClose $0
            Push "no"
            Return
        ${EndIf}
        ClearErrors
        FindNext $0 $1
        ${If} ${Errors}
            StrCpy $1 ""
        ${EndIf}
        Goto siguiente
FunctionEnd

Function ComprobarCarpeta
    Call SePuedeUsar
    Pop $0
    ${If} $0 != "si"
        MessageBox MB_OK|MB_ICONEXCLAMATION "Elige una carpeta nueva o vacía. La carpeta seleccionada se conserva intacta."
        Abort
    ${EndIf}
FunctionEnd

Section "Juego"
    Call SePuedeUsar
    Pop $0
    StrCmp $0 "si" +2
        Abort "La carpeta de destino ya contiene archivos."
    ${GetParent} "$INSTDIR" $Padre
    StrCmp $Padre "" 0 +2
        Abort "Elige una carpeta dentro de una unidad."
    CreateDirectory "$Padre"
    ClearErrors
    GetTempFileName $Obra "$Padre"
    IfErrors errorPreparar
    Delete "$Obra"
    ; A diferencia de CreateDirectory de NSIS, esta llamada exige que la ruta esté libre.
    System::Call 'kernel32::CreateDirectoryW(w "$Obra", p 0) i .r0'
    StrCmp $0 0 errorPreparar
    ClearErrors
    SetOutPath "$Obra"
    IfErrors errorExtraccion
    File /r "${JUEGO}/*"
    IfErrors errorExtraccion
    ; Soltar el directorio temporal antes de renombrarlo en el mismo volumen.
    SetOutPath "$Padre"
    Call SePuedeUsar
    Pop $0
    StrCmp $0 "si" 0 errorCambio
    ; RMDir sin /r solo admite directorios vacíos. Rename nunca sustituye un destino existente.
    RMDir "$INSTDIR"
    ClearErrors
    Rename "$Obra" "$INSTDIR"
    IfErrors errorCambio
    DetailPrint "Juego listo en $INSTDIR"
    Goto fin
    errorCambio:
        RMDir /r "$Obra"
        Abort "El destino cambió durante la copia o no admite escritura. Elige otra carpeta."
    errorExtraccion:
        SetOutPath "$Padre"
        RMDir /r "$Obra"
        Abort "No se pudo completar la copia de los archivos del juego."
    errorPreparar:
        Abort "No se pudo crear una carpeta temporal junto al destino seleccionado."
    fin:
SectionEnd
