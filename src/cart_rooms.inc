; One room: the dive, with its own kernel (cart_fixed.inc).
RoomSlice  .byte SL_MENU
RoomInitLo .byte <(DiveInit-1)
RoomInitHi .byte >(DiveInit-1)
RoomWorkLo .byte <(DiveWork-1)
RoomWorkHi .byte >(DiveWork-1)
RoomKernLo .byte <(WkKernel-1)
RoomKernHi .byte >(WkKernel-1)
