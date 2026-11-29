# Included by XValkyrie's top-level project; defer until its targets exist.
function(savepoint_add_xvalkyrie_bridge)
  if(NOT SAVEPOINT_BRIDGE_SOURCE OR NOT EXISTS "${SAVEPOINT_BRIDGE_SOURCE}")
    message(FATAL_ERROR "Set SAVEPOINT_BRIDGE_SOURCE to bridge.cpp")
  endif()
  add_executable(savepoint-xvalkyrie-bridge "${SAVEPOINT_BRIDGE_SOURCE}")
  target_link_libraries(savepoint-xvalkyrie-bridge PRIVATE xv_launcher xv_options)
endfunction()
cmake_language(DEFER CALL savepoint_add_xvalkyrie_bridge)
